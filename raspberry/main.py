import bluetooth
from machine import I2S, Pin
from pico_hoparlor import BellekDosyasi, akisi_cal
import struct
import time


SERVICE = "8b62d230-ecd4-4cfc-b2c1-cf25aae60290"
CONTROL = "8b62d231-ecd4-4cfc-b2c1-cf25aae60290"
AUDIO = "8b62d232-ecd4-4cfc-b2c1-cf25aae60290"
SPEAKER = "8b62d233-ecd4-4cfc-b2c1-cf25aae60290"
RATE = 16000
MAX_SECONDS = 4
BUTTON_GPIO = 14  # Physical pin 19.
DEBOUNCE_MS = 80
CHANNEL_OFFSET = 0  # L/R GND. Use 4 for L/R connected to 3V3.
MIC_SHIFT = 15  # 6 dB less gain than the original >> 14 conversion.
MIC_SETTLE_SAMPLES = RATE * 120 // 1000


class PicoSpeech:
    def __init__(self):
        self.pcm = bytearray(RATE * MAX_SECONDS * 2)
        self.pcm_view = memoryview(self.pcm)
        self.input = bytearray(1024)
        self.button = Pin(BUTTON_GPIO, Pin.IN, Pin.PULL_UP)
        self.recorded = 0
        self.requested = False
        self.ready = False
        self.batch = None
        self.restart = False
        self.conn = None
        self.mtu = 23
        self.chunk = 18
        self.play_size = 0
        self.play_received = 0
        self.play_requested = False
        self.wait_release = False
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.config(gap_name="Pico-Ses", mtu=247)
        service = (
            bluetooth.UUID(SERVICE),
            (
                (bluetooth.UUID(CONTROL), bluetooth.FLAG_WRITE),
                (bluetooth.UUID(AUDIO), bluetooth.FLAG_NOTIFY),
                (bluetooth.UUID(SPEAKER), bluetooth.FLAG_WRITE),
            ),
        )
        ((self.control, self.audio, self.speaker),) = self.ble.gatts_register_services((service,))
        self.ble.gatts_set_buffer(self.speaker, 244)
        self.ble.irq(self.on_event)
        self.advertise()

    def advertise(self):
        name = b"Pico-Ses"
        self.ble.gap_advertise(150000, adv_data=b"\x02\x01\x06" + bytes((len(name) + 1, 9)) + name)

    def on_event(self, event, data):
        if event == 1:  # Central connected.
            self.conn = data[0]
            self.mtu = 23
        elif event == 2:  # Central disconnected.
            self.conn = None
            self.restart = True
        elif event == 3 and data[1] == self.control:
            command = self.ble.gatts_read(self.control)
            if command == b"R":
                self.play_size = self.play_received = 0
                self.requested = True
                self.ready = False
            elif len(command) == 5 and command[0] == 80:
                size = struct.unpack_from("<I", command, 1)[0]
                if not 60 <= size <= len(self.pcm):
                    self.send(b"E")
                    return
                self.requested = self.ready = False
                self.batch = None
                self.play_size = size
                self.play_received = 0
                self.send(b"P" + struct.pack("<H", min(240, self.mtu - 7)))
            elif command == b"F":
                if self.play_size and self.play_received == self.play_size:
                    self.play_requested = True
                else:
                    self.send(b"E")
            elif self.ready and len(command) == 3:
                self.batch = struct.unpack("<HB", command)
        elif event == 3 and data[1] == self.speaker:
            self.receive_speaker(self.ble.gatts_read(self.speaker))
        elif event == 21 and data[0] == self.conn:  # MTU exchanged.
            self.mtu = data[1]

    def send(self, payload):
        if self.conn is None:
            return False
        self.ble.gatts_notify(self.conn, self.audio, payload)
        return True

    def receive_speaker(self, packet):
        if not self.play_size or len(packet) <= 4:
            self.send(b"E")
            return
        offset = struct.unpack_from("<I", packet)[0]
        end = offset + len(packet) - 4
        if offset == self.play_received and end <= self.play_size:
            self.pcm_view[offset:end] = packet[4:]
            self.play_received = end
        self.send(b"A" + struct.pack("<I", self.play_received))

    def send_batch(self, first, count):
        chunk = self.chunk
        for index in range(first, first + min(count, 16)):
            offset = index * chunk
            if offset >= self.recorded:
                return
            end = min(offset + chunk, self.recorded)
            payload = struct.pack("<H", index) + bytes(self.pcm_view[offset:end])
            if not self.send(payload):
                return
            time.sleep_ms(6)

    def record(self):
        mic = I2S(
            1, sck=Pin(10), ws=Pin(11), sd=Pin(12), mode=I2S.RX,
            bits=32, format=I2S.STEREO, rate=RATE, ibuf=4096,
        )
        pos = 0
        released_at = None
        reported_seconds = 0
        try:
            # Discard the measured power-up saturation before accepting audio.
            settled = 0
            while settled < MIC_SETTLE_SAMPLES and not self.restart:
                count = mic.readinto(self.input)
                if not count or count % 8:
                    raise OSError("Incomplete I2S frame")
                settled += count // 8
            if self.restart:
                return 0
            self.send(b"S")
            while pos < len(self.pcm) and not self.restart:
                if not self.button.value():
                    released_at = None
                elif released_at is None:
                    released_at = time.ticks_ms()
                elif time.ticks_diff(time.ticks_ms(), released_at) >= DEBOUNCE_MS:
                    break
                count = mic.readinto(self.input)
                if not count or count % 8:
                    raise OSError("Incomplete I2S frame")
                for offset in range(CHANNEL_OFFSET, count, 8):
                    sample = struct.unpack_from("<i", self.input, offset)[0] >> MIC_SHIFT
                    struct.pack_into("<h", self.pcm, pos, max(-32768, min(32767, sample)))
                    pos += 2
                    seconds = pos // (RATE * 2)
                    if seconds > reported_seconds:
                        reported_seconds = seconds
                        self.send(b"T" + bytes((seconds,)))
                    if pos == len(self.pcm):
                        return pos
        finally:
            mic.deinit()
        return pos

    def stable_button(self, value):
        start = time.ticks_ms()
        while not self.restart and self.button.value() == value:
            if time.ticks_diff(time.ticks_ms(), start) >= DEBOUNCE_MS:
                return True
            time.sleep_ms(5)
        return False

    def run(self):
        while True:
            if self.restart:
                self.requested = self.restart = False
                self.ready = False
                self.batch = None
                self.play_size = self.play_received = 0
                self.play_requested = False
                self.wait_release = False
                self.advertise()
            if self.play_requested:
                self.play_requested = False
                try:
                    akisi_cal(BellekDosyasi(self.pcm_view[:self.play_size]))
                    self.send(b"K")
                except (OSError, ValueError) as error:
                    print(error)
                    self.send(b"E")
                finally:
                    self.play_size = self.play_received = 0
            if self.wait_release and self.stable_button(1):
                self.wait_release = False
            if self.requested and not self.wait_release and not self.button.value():
                if not self.stable_button(0):
                    continue
                self.requested = False
                try:
                    self.recorded = self.record()
                    if self.recorded == len(self.pcm):
                        self.wait_release = True
                        self.send(b"L")
                    else:
                        while not self.restart and not self.stable_button(1):
                            time.sleep_ms(10)
                    if not self.restart:
                        if self.recorded:
                            self.ready = True
                            self.chunk = (self.mtu - 5) & ~1
                            self.send(struct.pack("<HI", self.chunk, self.recorded))
                        else:
                            self.send(b"Z")
                except OSError as error:
                    print(error)
                    try:
                        self.send(b"E")
                    except OSError:
                        pass
            if self.batch is not None:
                first, count = self.batch
                self.batch = None
                try:
                    self.send_batch(first, count)
                except OSError as error:
                    print(error)
            time.sleep_ms(10)


if __name__ == "__main__":
    PicoSpeech().run()

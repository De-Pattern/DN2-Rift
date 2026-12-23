"""The frame's master tuning, +0xa58, tenths of a hertz (the DSP: R11 = 0.1 x this, 0x1c2888, stored to each FM TONE voice
at +0x238). The runner's frames left it 0, so FM TONE ran at 0 Hz whatever the note. install(R) puts 4400 (DNFW_TUNE)."""
import os
def install(R):
    v = int(os.environ.get("DNFW_TUNE", "4400"), 0); was = R.FR.Frame.to_bytes
    def to_bytes(self):
        if self.get(0xA58) == 0: self.put(0xA58, v)
        return was(self)
    R.FR.Frame.to_bytes = to_bytes

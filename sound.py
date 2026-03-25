import numpy as np
import pygame

from config import BEEP_FREQUENCY, SAMPLE_RATE, BEEP_VOLUME


class Sound:
    def __init__(self):
        pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
        self.beep_sound = self._generate_beep()
        self.playing = False

    def _generate_beep(self):
        """Generate a square wave beep tone."""
        duration = 0.5  # seconds (will loop)
        num_samples = int(SAMPLE_RATE * duration)
        period = SAMPLE_RATE / BEEP_FREQUENCY

        # Build square wave: +amplitude for first half period, -amplitude for second
        amplitude = int(32767 * BEEP_VOLUME)
        mono = np.zeros(num_samples, dtype=np.int16)
        for i in range(num_samples):
            if (i % int(period)) < (int(period) // 2):
                mono[i] = amplitude
            else:
                mono[i] = -amplitude

        # Pygame mixer defaults to stereo — provide 2D array (samples x 2 channels)
        buf = np.column_stack((mono, mono))
        sound = pygame.sndarray.make_sound(buf)
        return sound

    def start(self):
        """Start playing the beep (loops until stopped)."""
        if not self.playing:
            self.beep_sound.play(loops=-1)
            self.playing = True

    def stop(self):
        """Stop the beep."""
        if self.playing:
            self.beep_sound.stop()
            self.playing = False

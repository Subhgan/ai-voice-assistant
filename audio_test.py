import sounddevice as sd
import numpy as np

print("Playing speaker test...")

# 3 seconds ki test sound
duration = 3
frequency = 440
sample_rate = 44100

t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
sound = 0.3 * np.sin(2 * np.pi * frequency * t)

sd.play(sound, samplerate=sample_rate, device=3)
sd.wait()

print("Speaker test finished!")
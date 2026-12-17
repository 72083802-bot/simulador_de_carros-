import math
import struct

import pygame


SAMPLE_RATE = 22050


def _pcm_sample(value, channels):
    sample = struct.pack("<h", max(-32767, min(32767, int(value * 32767))))
    return sample * channels


def _make_music(channels):
    notes = (261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 349.23,
             261.63, 329.63, 392.00, 523.25, 440.00, 392.00, 329.63, 293.66)
    step_samples = SAMPLE_RATE // 2
    pcm = bytearray()
    for step, frequency in enumerate(notes):
        bass = (130.81, 146.83, 110.00, 164.81)[(step // 4) % 4]
        for sample in range(step_samples):
            t = sample / SAMPLE_RATE
            edge = min(1.0, sample / 700, (step_samples - sample) / 1400)
            melody = math.sin(2 * math.pi * frequency * t) * 0.62
            overtone = math.sin(2 * math.pi * frequency * 2 * t) * 0.14
            harmony = math.sin(2 * math.pi * frequency * 1.25 * t) * 0.18
            low = math.sin(2 * math.pi * bass * t) * 0.30
            pcm.extend(_pcm_sample((melody + overtone + harmony + low) * edge * 0.48, channels))
    return pygame.mixer.Sound(buffer=bytes(pcm))


def _make_engine(frequency, channels):
    sample_count = SAMPLE_RATE // 2
    pcm = bytearray()
    for sample in range(sample_count):
        t = sample / SAMPLE_RATE
        pulse = 0.72 + 0.28 * math.sin(2 * math.pi * 2 * t)
        wave = math.sin(2 * math.pi * frequency * t)
        wave += 0.32 * math.sin(2 * math.pi * frequency * 2 * t)
        pcm.extend(_pcm_sample(wave * pulse * 0.4, channels))
    return pygame.mixer.Sound(buffer=bytes(pcm))


def _make_effect(start_frequency, end_frequency, duration, channels, volume=0.55):
    sample_count = int(SAMPLE_RATE * duration)
    pcm = bytearray()
    phase = 0.0
    for sample in range(sample_count):
        progress = sample / max(1, sample_count - 1)
        frequency = start_frequency + (end_frequency - start_frequency) * progress
        phase += 2 * math.pi * frequency / SAMPLE_RATE
        envelope = min(1.0, sample / 160, (sample_count - sample) / 900)
        pcm.extend(_pcm_sample(math.sin(phase) * envelope * volume, channels))
    return pygame.mixer.Sound(buffer=bytes(pcm))


class AudioManager:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.mode = "MENU"
        self.engine_stage = -1
        self.music_sound = None
        self.music_channel = None
        self.engine_channel = None
        self.sounds = {}
        self.engine_sounds = []

        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(SAMPLE_RATE, -16, 2, 512)
            mixer_info = pygame.mixer.get_init()
            if mixer_info is None or mixer_info[0] != SAMPLE_RATE or mixer_info[1] != -16:
                raise pygame.error("El mezclador no admite audio PCM de 16 bits a 22050 Hz.")
            channels = mixer_info[2]

            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(2)
            self.music_channel = pygame.mixer.Channel(0)
            self.engine_channel = pygame.mixer.Channel(1)
            self.sounds = {
                "start": _make_effect(280, 720, 0.22, channels),
                "collision": _make_effect(180, 55, 0.32, channels, 0.8),
                "success": _make_effect(520, 980, 0.48, channels),
                "warning": _make_effect(660, 440, 0.25, channels),
                "horn": _make_effect(430, 410, 0.36, channels, 0.7),
            }
            self.engine_sounds = [_make_engine(freq, channels) for freq in (48, 68, 92)]
            self.music_sound = _make_music(channels)
            self.music_sound.set_volume(0.46)
            self.music_channel.play(self.music_sound, loops=-1)
            self.enabled = True
        except pygame.error as error:
            print(f"Audio desactivado: {error}")

    def set_mode(self, mode):
        if not self.enabled:
            return
        self.mode = mode
        if mode not in ("DRIVE", "PARK"):
            self.engine_channel.stop()
            self.engine_stage = -1
        elif self.engine_stage < 0:
            self.engine_stage = 0
            self.engine_channel.play(self.engine_sounds[0], loops=-1)
            self.engine_channel.set_volume(0.12 if not self.muted else 0.0)

    def update_engine(self, speed_ratio):
        if not self.enabled or self.mode not in ("DRIVE", "PARK"):
            return
        stage = 0 if speed_ratio < 0.32 else (1 if speed_ratio < 0.68 else 2)
        if stage != self.engine_stage:
            self.engine_stage = stage
            self.engine_channel.play(self.engine_sounds[stage], loops=-1)
        volume = 0.08 + min(1.0, max(0.0, speed_ratio)) * 0.15
        self.engine_channel.set_volume(0.0 if self.muted else volume)

    def play(self, sound_name):
        if self.enabled and not self.muted and sound_name in self.sounds:
            self.sounds[sound_name].play()

    def toggle_mute(self):
        self.muted = not self.muted
        if self.enabled:
            self.music_channel.set_volume(0.0 if self.muted else 0.46)
            if self.mode in ("DRIVE", "PARK"):
                self.engine_channel.set_volume(0.0 if self.muted else 0.2)

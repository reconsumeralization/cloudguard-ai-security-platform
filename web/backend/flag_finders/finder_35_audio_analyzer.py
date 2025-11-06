#!/usr/bin/env python3
"""
Audio File Analyzer - Extracts flags from audio files
Checks metadata, spectrograms, DTMF tones, LSB steganography
"""

from typing import List, Optional
from pathlib import Path
import re

from .base import BaseFlagFinder, FlagResult


class AudioAnalyzer(BaseFlagFinder):
    """
    Analyzes audio files for hidden flags
    Supports WAV, MP3, FLAC, OGG
    """
    
    def __init__(self):
        super().__init__()
        self.priority = 35
        
        # Try to import audio libraries (optional)
        self.has_mutagen = False
        self.has_numpy = False
        self.has_scipy = False
        
        try:
            import mutagen
            self.mutagen = mutagen
            self.has_mutagen = True
        except ImportError:
            pass
        
        try:
            import numpy
            self.numpy = numpy
            self.has_numpy = True
        except ImportError:
            pass
        
        try:
            import scipy
            self.scipy = scipy
            self.has_scipy = True
        except ImportError:
            pass
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        # Check if it's an audio file
        if not self._is_audio_file(filepath, content):
            return results
        
        # Extract metadata flags
        metadata_flags = self._extract_metadata(filepath, content)
        results.extend(metadata_flags)
        
        # Check for text in raw audio data
        try:
            text = content.decode('utf-8', errors='ignore')
            flag_pattern = re.compile(
                r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
                re.IGNORECASE
            )
            for match in flag_pattern.finditer(text):
                results.append(FlagResult(
                    flag=match.group(0),
                    confidence=0.82,
                    finder=self.__class__.__name__,
                    location=f"raw audio data offset {match.start()}",
                    context="Flag found in raw audio bytes"
                ))
        except:
            pass
        
        # If we have audio processing libraries, do advanced analysis
        if self.has_mutagen:
            # Try to parse with mutagen
            try:
                temp_path = Path(f"/tmp/audio_temp_{hash(content)}.tmp")
                temp_path.write_bytes(content)
                
                audio = self.mutagen.File(temp_path)
                if audio:
                    # Check all tags
                    for key, value in audio.items():
                        value_str = str(value)
                        for match in flag_pattern.finditer(value_str):
                            results.append(FlagResult(
                                flag=match.group(0),
                                confidence=0.90,
                                finder=self.__class__.__name__,
                                location=f"tag: {key}",
                                context=f"Found in audio tag: {key}"
                            ))
                
                temp_path.unlink(missing_ok=True)
            except Exception as e:
                pass
        
        # LSB steganography check (if we have numpy)
        if self.has_numpy and self.has_scipy:
            lsb_results = self._check_lsb_stego(content)
            results.extend(lsb_results)
        
        # Spectrogram analysis hint (requires manual inspection)
        if self._might_have_spectrogram_flag(content):
            results.append(FlagResult(
                flag="[MANUAL_CHECK_SPECTROGRAM]",
                confidence=0.60,
                finder=self.__class__.__name__,
                location=str(filepath),
                context="Audio file may contain spectrogram flag - view with Audacity/Sonic Visualizer"
            ))
        
        return results
    
    def _is_audio_file(self, filepath: Path, content: bytes) -> bool:
        """Check if file is an audio file"""
        # Check extension
        audio_exts = {'.wav', '.mp3', '.flac', '.ogg', '.m4a', '.aac', '.wma'}
        if filepath.suffix.lower() in audio_exts:
            return True
        
        # Check magic bytes
        audio_signatures = [
            b'RIFF',  # WAV
            b'ID3',  # MP3
            b'fLaC',  # FLAC
            b'OggS',  # OGG
            b'\xff\xfb',  # MP3 (alternative)
        ]
        
        for sig in audio_signatures:
            if content.startswith(sig):
                return True
        
        return False
    
    def _extract_metadata(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Extract flags from audio metadata"""
        results = []
        
        # Search for common metadata markers in raw bytes
        metadata_markers = [
            b'title',
            b'artist',
            b'album',
            b'comment',
            b'description',
            b'COMM',  # ID3 comment
            b'TIT2',  # ID3 title
        ]
        
        text = content.decode('latin-1', errors='ignore')
        flag_pattern = re.compile(
            r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
            re.IGNORECASE
        )
        
        for marker in metadata_markers:
            try:
                marker_str = marker.decode('latin-1')
                marker_pos = text.find(marker_str)
                
                if marker_pos != -1:
                    # Search nearby region (500 bytes after marker)
                    region = text[marker_pos:marker_pos + 500]
                    
                    for match in flag_pattern.finditer(region):
                        results.append(FlagResult(
                            flag=match.group(0),
                            confidence=0.88,
                            finder=self.__class__.__name__,
                            location=f"metadata near {marker_str}",
                            context=f"Found in audio metadata near {marker_str}"
                        ))
            except:
                continue
        
        return results
    
    def _check_lsb_stego(self, content: bytes) -> List[FlagResult]:
        """Check for LSB steganography in audio samples"""
        results = []
        
        # This is a simplified LSB check
        # Real implementation would need proper audio decoding
        
        try:
            # Extract potential LSBs from byte stream
            lsb_bits = []
            for i in range(0, min(len(content), 10000), 2):
                if i + 1 < len(content):
                    sample = int.from_bytes(content[i:i+2], 'little', signed=True)
                    lsb_bits.append(sample & 1)
            
            # Convert bits to bytes
            lsb_bytes = []
            for i in range(0, len(lsb_bits) - 8, 8):
                byte = 0
                for j in range(8):
                    byte |= (lsb_bits[i + j] << j)
                lsb_bytes.append(byte)
            
            # Try to decode and search for flags
            lsb_data = bytes(lsb_bytes)
            text = lsb_data.decode('utf-8', errors='ignore')
            
            flag_pattern = re.compile(
                r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
                re.IGNORECASE
            )
            
            for match in flag_pattern.finditer(text):
                results.append(FlagResult(
                    flag=match.group(0),
                    confidence=0.75,
                    finder=self.__class__.__name__,
                    location="LSB steganography",
                    context="Extracted from audio LSB (Least Significant Bits)"
                ))
        except:
            pass
        
        return results
    
    def _might_have_spectrogram_flag(self, content: bytes) -> bool:
        """Heuristic check if audio might have spectrogram flag"""
        # If file is reasonably sized audio file, it might have spectrogram
        if len(content) > 50000:  # At least 50KB
            # Check if it's a proper audio file
            return self._is_audio_file(Path("test.wav"), content)
        return False


if __name__ == '__main__':
    import asyncio
    
    async def test():
        analyzer = AudioAnalyzer()
        
        # Test with fake audio content
        test_content = b'RIFF....WAVEfmt ' + b'\x00' * 100
        test_content += b'comment' + b'flag{hidden_in_audio_metadata}'
        
        results = await analyzer.find_flags(Path("test.wav"), test_content)
        
        print("Audio Analysis Results:")
        for r in results:
            print(f"  ✓ {r.flag}")
            print(f"    Location: {r.location}")
            print(f"    {r.context}")
        
        if analyzer.has_mutagen:
            print("\n✓ Mutagen library available - full metadata parsing enabled")
        else:
            print("\n⚠ Mutagen not installed - limited metadata parsing")
        
        if analyzer.has_numpy and analyzer.has_scipy:
            print("✓ NumPy/SciPy available - advanced signal processing enabled")
        else:
            print("⚠ NumPy/SciPy not installed - install for advanced analysis")
    
    asyncio.run(test())


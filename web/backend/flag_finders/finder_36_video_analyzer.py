#!/usr/bin/env python3
"""
Video File Analyzer - Extracts flags from video files
Checks metadata, subtitles, frame analysis, embedded data
"""

from typing import List
from pathlib import Path
import re

from .base import BaseFlagFinder, FlagResult


class VideoAnalyzer(BaseFlagFinder):
    """
    Analyzes video files for hidden flags
    Supports MP4, AVI, MKV, MOV, WebM
    """
    
    def __init__(self):
        super().__init__()
        self.priority = 36
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        # Check if it's a video file
        if not self._is_video_file(filepath, content):
            return results
        
        # Search in raw video data for flags
        try:
            text = content.decode('latin-1', errors='ignore')
            flag_pattern = re.compile(
                r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
                re.IGNORECASE
            )
            
            for match in flag_pattern.finditer(text):
                results.append(FlagResult(
                    flag=match.group(0),
                    confidence=0.83,
                    finder=self.__class__.__name__,
                    location=f"offset {match.start()}",
                    context="Flag found in video container data"
                ))
        except:
            pass
        
        # Check for subtitle/caption streams
        subtitle_markers = [b'WEBVTT', b'srt', b'SubRip', b'[Subtitle]', b'<sami>']
        for marker in subtitle_markers:
            if marker in content:
                # Extract region around subtitle marker
                pos = content.find(marker)
                region = content[pos:pos + 5000]
                
                try:
                    text = region.decode('utf-8', errors='ignore')
                    for match in flag_pattern.finditer(text):
                        results.append(FlagResult(
                            flag=match.group(0),
                            confidence=0.90,
                            finder=self.__class__.__name__,
                            location=f"subtitle track near {marker.decode('latin-1')}",
                            context="Flag found in video subtitles/captions"
                        ))
                except:
                    pass
        
        # Check for metadata in video containers
        metadata_flags = self._extract_metadata(content)
        results.extend(metadata_flags)
        
        # Check for frame suggestions
        if self._might_have_frame_flag(filepath, content):
            results.append(FlagResult(
                flag="[MANUAL_CHECK_FRAMES]",
                confidence=0.55,
                finder=self.__class__.__name__,
                location=str(filepath),
                context="Video may contain flag in specific frames - use ffmpeg to extract: ffmpeg -i video.mp4 frame_%04d.png"
            ))
        
        return results
    
    def _is_video_file(self, filepath: Path, content: bytes) -> bool:
        """Check if file is a video file"""
        # Check extension
        video_exts = {'.mp4', '.avi', '.mkv', '.mov', '.webm', '.flv', '.wmv', '.m4v'}
        if filepath.suffix.lower() in video_exts:
            return True
        
        # Check magic bytes
        video_signatures = [
            (b'\x00\x00\x00\x18ftypmp4', 'mp4'),  # MP4
            (b'\x00\x00\x00\x20ftypisom', 'mp4'),  # MP4 ISO
            (b'\x00\x00\x00\x14ftyp', 'mp4'),  # MP4 variant
            (b'RIFF', 'avi'),  # AVI (need to check for AVI after RIFF)
            (b'\x1aE\xdf\xa3', 'mkv'),  # MKV/WebM
        ]
        
        for sig, _ in video_signatures:
            if content.startswith(sig):
                return True
        
        # Check for AVI after RIFF
        if content.startswith(b'RIFF') and b'AVI ' in content[:20]:
            return True
        
        return False
    
    def _extract_metadata(self, content: bytes) -> List[FlagResult]:
        """Extract flags from video metadata"""
        results = []
        
        # Common metadata atoms/boxes in MP4/MOV
        metadata_markers = [
            b'moov',  # Movie atom
            b'udta',  # User data
            b'meta',  # Metadata
            b'\xa9cmt',  # Comment
            b'\xa9des',  # Description
            b'\xa9nam',  # Name
            b'desc',  # Description
        ]
        
        flag_pattern = re.compile(
            r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
            re.IGNORECASE
        )
        
        for marker in metadata_markers:
            pos = 0
            while True:
                pos = content.find(marker, pos)
                if pos == -1:
                    break
                
                # Extract region around marker
                region = content[pos:pos + 1000]
                
                try:
                    text = region.decode('utf-8', errors='ignore')
                    for match in flag_pattern.finditer(text):
                        results.append(FlagResult(
                            flag=match.group(0),
                            confidence=0.88,
                            finder=self.__class__.__name__,
                            location=f"metadata atom near {marker}",
                            context=f"Found in video metadata container"
                        ))
                except:
                    pass
                
                pos += len(marker)
        
        return results
    
    def _might_have_frame_flag(self, filepath: Path, content: bytes) -> bool:
        """Check if video might have flag in specific frames"""
        # If it's a valid video file and reasonably sized
        return self._is_video_file(filepath, content) and len(content) > 100000


if __name__ == '__main__':
    import asyncio
    
    async def test():
        analyzer = VideoAnalyzer()
        
        # Test with fake video content
        test_content = b'\x00\x00\x00\x18ftypmp4\x00'
        test_content += b'\x00' * 100
        test_content += b'udta' + b'flag{hidden_in_video_metadata}'
        test_content += b'\x00' * 100
        test_content += b'WEBVTT\n\n00:00:01.000 --> 00:00:05.000\nflag{subtitle_flag}'
        
        results = await analyzer.find_flags(Path("test.mp4"), test_content)
        
        print("Video Analysis Results:")
        for r in results:
            print(f"  ✓ {r.flag}")
            print(f"    Location: {r.location}")
            print(f"    {r.context}")
    
    asyncio.run(test())


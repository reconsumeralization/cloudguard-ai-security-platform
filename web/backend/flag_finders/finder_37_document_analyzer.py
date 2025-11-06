#!/usr/bin/env python3
"""
Document Analyzer - Extracts flags from PDF, Office documents
Checks metadata, hidden text, embedded objects, annotations
"""

from typing import List
from pathlib import Path
import re
import zipfile
import io

from .base import BaseFlagFinder, FlagResult


class DocumentAnalyzer(BaseFlagFinder):
    """
    Analyzes document files for hidden flags
    Supports PDF, DOCX, XLSX, PPTX, ODT, ODS
    """
    
    def __init__(self):
        super().__init__()
        self.priority = 37
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        file_type = self._detect_document_type(filepath, content)
        
        if file_type == 'pdf':
            results.extend(await self._analyze_pdf(filepath, content))
        elif file_type == 'office_xml':  # DOCX, XLSX, PPTX
            results.extend(await self._analyze_office_xml(filepath, content))
        elif file_type == 'odf':  # ODT, ODS, ODP
            results.extend(await self._analyze_odf(filepath, content))
        elif file_type == 'rtf':
            results.extend(await self._analyze_rtf(filepath, content))
        
        return results
    
    def _detect_document_type(self, filepath: Path, content: bytes) -> str:
        """Detect document type"""
        # Check magic bytes
        if content.startswith(b'%PDF'):
            return 'pdf'
        elif content.startswith(b'PK\x03\x04'):
            # ZIP-based format (Office or ODF)
            if b'word/' in content[:1000] or b'xl/' in content[:1000] or b'ppt/' in content[:1000]:
                return 'office_xml'
            elif b'content.xml' in content[:1000]:
                return 'odf'
        elif content.startswith(b'{\\rtf'):
            return 'rtf'
        
        # Check extension
        ext = filepath.suffix.lower()
        if ext == '.pdf':
            return 'pdf'
        elif ext in ['.docx', '.xlsx', '.pptx']:
            return 'office_xml'
        elif ext in ['.odt', '.ods', '.odp']:
            return 'odf'
        elif ext == '.rtf':
            return 'rtf'
        
        return 'unknown'
    
    async def _analyze_pdf(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Analyze PDF file"""
        results = []
        
        # Search in raw PDF content
        try:
            text = content.decode('latin-1', errors='ignore')
            flag_pattern = re.compile(
                r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
                re.IGNORECASE
            )
            
            for match in flag_pattern.finditer(text):
                results.append(FlagResult(
                    flag=match.group(0),
                    confidence=0.84,
                    finder=self.__class__.__name__,
                    location=f"PDF offset {match.start()}",
                    context="Flag found in PDF structure"
                ))
        except:
            pass
        
        # Check PDF metadata
        metadata_markers = [
            b'/Title', b'/Author', b'/Subject', b'/Keywords',
            b'/Creator', b'/Producer', b'/CreationDate'
        ]
        
        for marker in metadata_markers:
            if marker in content:
                pos = content.find(marker)
                region = content[pos:pos + 500]
                
                try:
                    text = region.decode('utf-8', errors='ignore')
                    flag_pattern = re.compile(
                        r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
                        re.IGNORECASE
                    )
                    for match in flag_pattern.finditer(text):
                        results.append(FlagResult(
                            flag=match.group(0),
                            confidence=0.90,
                            finder=self.__class__.__name__,
                            location=f"PDF metadata: {marker.decode('latin-1')}",
                            context="Flag in PDF metadata"
                        ))
                except:
                    pass
        
        # Check for hidden/white text
        if b'/Color' in content and (b'[1 1 1]' in content or b'[255 255 255]' in content):
            results.append(FlagResult(
                flag="[MANUAL_CHECK_WHITE_TEXT]",
                confidence=0.65,
                finder=self.__class__.__name__,
                location=str(filepath),
                context="PDF may contain white text on white background - select all text in PDF viewer"
            ))
        
        # Check for JavaScript
        if b'/JS' in content or b'/JavaScript' in content:
            results.append(FlagResult(
                flag="[CHECK_PDF_JAVASCRIPT]",
                confidence=0.60,
                finder=self.__class__.__name__,
                location=str(filepath),
                context="PDF contains JavaScript - extract with: qpdf --qdf input.pdf output.pdf"
            ))
        
        return results
    
    async def _analyze_office_xml(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Analyze Office XML documents (DOCX, XLSX, PPTX)"""
        results = []
        
        try:
            # Open as ZIP
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                # Extract all XML files
                for file_info in zf.filelist:
                    if file_info.filename.endswith('.xml') or file_info.filename.endswith('.rels'):
                        try:
                            xml_content = zf.read(file_info.filename)
                            text = xml_content.decode('utf-8', errors='ignore')
                            
                            flag_pattern = re.compile(
                                r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
                                re.IGNORECASE
                            )
                            
                            for match in flag_pattern.finditer(text):
                                results.append(FlagResult(
                                    flag=match.group(0),
                                    confidence=0.92,
                                    finder=self.__class__.__name__,
                                    location=f"Office XML: {file_info.filename}",
                                    context=f"Flag in document component: {file_info.filename}"
                                ))
                        except:
                            continue
                
                # Check for hidden slides/sheets
                if 'ppt/slides/hidden' in str(zf.namelist()):
                    results.append(FlagResult(
                        flag="[CHECK_HIDDEN_SLIDES]",
                        confidence=0.70,
                        finder=self.__class__.__name__,
                        location=str(filepath),
                        context="PowerPoint has hidden slides - unhide in slide sorter view"
                    ))
                
                # Check for very hidden Excel sheets
                workbook_files = [f for f in zf.namelist() if 'workbook.xml' in f]
                for wb_file in workbook_files:
                    wb_content = zf.read(wb_file).decode('utf-8', errors='ignore')
                    if 'state="veryHidden"' in wb_content or 'state="hidden"' in wb_content:
                        results.append(FlagResult(
                            flag="[CHECK_HIDDEN_SHEETS]",
                            confidence=0.70,
                            finder=self.__class__.__name__,
                            location=str(filepath),
                            context="Excel has hidden/very hidden sheets - unhide via VBA or XML editing"
                        ))
        
        except Exception as e:
            pass
        
        return results
    
    async def _analyze_odf(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Analyze ODF documents (ODT, ODS, ODP)"""
        results = []
        
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                # Check content.xml and meta.xml
                for xml_file in ['content.xml', 'meta.xml', 'styles.xml']:
                    if xml_file in zf.namelist():
                        try:
                            xml_content = zf.read(xml_file)
                            text = xml_content.decode('utf-8', errors='ignore')
                            
                            flag_pattern = re.compile(
                                r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
                                re.IGNORECASE
                            )
                            
                            for match in flag_pattern.finditer(text):
                                results.append(FlagResult(
                                    flag=match.group(0),
                                    confidence=0.91,
                                    finder=self.__class__.__name__,
                                    location=f"ODF: {xml_file}",
                                    context=f"Flag in ODF {xml_file}"
                                ))
                        except:
                            continue
        
        except:
            pass
        
        return results
    
    async def _analyze_rtf(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Analyze RTF documents"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            flag_pattern = re.compile(
                r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
                re.IGNORECASE
            )
            
            for match in flag_pattern.finditer(text):
                results.append(FlagResult(
                    flag=match.group(0),
                    confidence=0.85,
                    finder=self.__class__.__name__,
                    location=f"RTF offset {match.start()}",
                    context="Flag in RTF document"
                ))
            
            # Check for hidden text (RTF uses \v for hidden text)
            if r'\v ' in text:
                results.append(FlagResult(
                    flag="[CHECK_HIDDEN_RTF_TEXT]",
                    confidence=0.68,
                    finder=self.__class__.__name__,
                    location=str(filepath),
                    context="RTF contains hidden text marker - view with text editor"
                ))
        
        except:
            pass
        
        return results


if __name__ == '__main__':
    import asyncio
    
    async def test():
        analyzer = DocumentAnalyzer()
        
        # Test PDF
        pdf_content = b'%PDF-1.4\n'
        pdf_content += b'/Title (flag{pdf_metadata_flag})\n'
        pdf_content += b'1 0 obj\n'
        pdf_content += b'Some content with flag{pdf_content_flag}\n'
        
        results = await analyzer.find_flags(Path("test.pdf"), pdf_content)
        
        print("Document Analysis Results:")
        for r in results:
            print(f"  ✓ {r.flag}")
            print(f"    Location: {r.location}")
            print(f"    {r.context}")
    
    asyncio.run(test())


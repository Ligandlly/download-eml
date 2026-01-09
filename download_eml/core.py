"""EML附件提取核心模块"""

import re
from email import policy
from email.parser import BytesParser
from email.header import decode_header
from pathlib import Path
from typing import Optional


class AttachmentExtractor:
    """EML文件附件提取器"""

    # 文件名去重正则：处理 (1), (2) 等后缀
    DUPLICATE_PATTERN = re.compile(r'\s*\(\d+\)$')

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def extract_from_file(self, eml_path: Path) -> list[dict]:
        """从单个EML文件提取所有附件"""
        attachments = []

        with open(eml_path, 'rb') as f:
            msg = BytesParser(policy=policy.default).parse(f)

        self._extract_parts(msg, attachments, eml_path.stem)

        return attachments

    def _extract_parts(self, part, attachments: list, email_prefix: str):
        """递归遍历邮件的所有部分，提取附件"""
        content_disposition = part.get('Content-Disposition', '')

        # 检查是否为附件
        if 'attachment' in content_disposition or part.get_filename():
            filename = part.get_filename()

            if filename:
                # 处理编码后的文件名
                filename = self._decode_filename(filename)

                # 获取附件内容
                payload = part.get_payload(decode=True)

                if payload:
                    # 生成唯一文件名避免冲突
                    saved_path = self._get_unique_path(filename)

                    # 保存附件
                    with open(saved_path, 'wb') as f:
                        f.write(payload)

                    attachments.append({
                        'original_name': filename,
                        'saved_name': saved_path.name,
                        'size': len(payload),
                        'email_prefix': email_prefix
                    })

        # 递归处理多部分消息
        if part.is_multipart():
            for sub_part in part.iter_parts():
                self._extract_parts(sub_part, attachments, email_prefix)

    def _decode_filename(self, filename: str) -> str:
        """解码邮件中的文件名（处理编码问题）"""
        decoded_parts = decode_header(filename)
        if decoded_parts[0][1]:
            # 如果有编码，使用解码后的值
            decoded = decoded_parts[0][0]
            if isinstance(decoded, bytes):
                filename = decoded.decode('utf-8', errors='replace')
        return filename

    def _get_unique_path(self, filename: str) -> Path:
        """生成唯一的文件保存路径，避免覆盖"""
        base_name = Path(filename).stem
        suffix = Path(filename).suffix
        candidate = self.output_dir / filename

        if not candidate.exists():
            return candidate

        # 如果文件已存在，尝试添加 (1), (2) 等后缀
        counter = 1
        while True:
            new_name = f"{base_name} ({counter}){suffix}"
            new_path = self.output_dir / new_name
            if not new_path.exists():
                return new_path
            counter += 1


def extract_all_attachments(
    source_dir: Path,
    output_dir: Path,
    recursive: bool = False
) -> dict:
    """从目录中所有EML文件提取附件"""
    extractor = AttachmentExtractor(output_dir)

    # 收集所有eml文件
    pattern = '**/*.eml' if recursive else '*.eml'
    eml_files = list(source_dir.glob(pattern))

    if not eml_files:
        return {'success': 0, 'failed': 0, 'attachments': [], 'errors': []}

    results = {
        'success': 0,
        'failed': 0,
        'attachments': [],
        'errors': []
    }

    for eml_file in eml_files:
        try:
            attachments = extractor.extract_from_file(eml_file)
            results['success'] += len(attachments)
            results['attachments'].extend([
                {**att, 'source_file': str(eml_file)} for att in attachments
            ])
        except Exception as e:
            results['failed'] += 1
            results['errors'].append({
                'file': str(eml_file),
                'error': str(e)
            })

    return results

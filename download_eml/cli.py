"""命令行接口模块"""

import argparse
from pathlib import Path
from .core import extract_all_attachments


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='批量提取EML邮件文件中的附件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s ./emails -o ./attachments          # 提取当前目录下所有eml附件
  %(prog)s ./emails -o ./attachments -r       # 递归搜索子目录
        """
    )

    parser.add_argument(
        'source',
        type=Path,
        help='EML文件所在目录'
    )

    parser.add_argument(
        '-o', '--output',
        type=Path,
        default=Path('attachments'),
        help='附件输出目录 (默认: ./attachments)'
    )

    parser.add_argument(
        '-r', '--recursive',
        action='store_true',
        help='递归搜索子目录中的EML文件'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='模拟运行，仅显示将要处理的文件'
    )

    return parser.parse_args()


def main():
    """命令行入口"""
    args = parse_args()

    if not args.source.exists():
        print(f"错误: 源目录不存在: {args.source}")
        return 1

    if not args.source.is_dir():
        print(f"错误: 路径不是目录: {args.source}")
        return 1

    # 显示运行信息
    print(f"源目录: {args.source}")
    print(f"输出目录: {args.output}")
    print(f"递归搜索: {'是' if args.recursive else '否'}")
    print()

    # 执行提取
    results = extract_all_attachments(
        args.source,
        args.output,
        args.recursive
    )

    # 输出结果
    print("=" * 50)
    print(f"处理完成!")
    print(f"成功提取: {results['success']} 个附件")
    print(f"处理失败: {results['failed']} 个文件")
    print()

    if results['errors']:
        print("错误详情:")
        for err in results['errors'][:5]:  # 只显示前5个
            print(f"  - {err['file']}: {err['error']}")
        if len(results['errors']) > 5:
            print(f"  ... 共 {len(results['errors'])} 个错误")

    return 0 if results['failed'] == 0 else 1

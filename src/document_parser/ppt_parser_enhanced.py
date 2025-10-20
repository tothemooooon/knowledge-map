# -*- coding: utf-8 -*-
"""
增强版货币金融学PPT解析模块
改进了异常处理、日志记录和性能优化
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import time
import traceback

try:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False
    logging.warning("python-pptx not available, PPT parsing will be disabled")

import re


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ppt_parser.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class SlideContent:
    """幻灯片内容数据类"""
    slide_number: int
    title: str
    content: List[str]
    notes: str = ""
    slide_layout: str = ""
    images: List[str] = None  # 新增：图片信息

    def __post_init__(self):
        if self.images is None:
            self.images = []


@dataclass
class PPTDocument:
    """PPT文档数据类"""
    file_name: str
    file_path: str
    total_slides: int
    slides: List[SlideContent]
    metadata: Dict[str, Any]
    parse_time: float = 0.0  # 新增：解析时间
    parse_status: str = "success"  # 新增：解析状态
    error_message: str = ""  # 新增：错误信息


class EnhancedMonetaryFinancePPTParser:
    """增强版货币金融学PPT解析器"""

    def __init__(self, max_slides: int = 200, min_text_length: int = 2):
        """
        初始化解析器

        Args:
            max_slides: 最大处理幻灯片数量
            min_text_length: 最小文本长度
        """
        if not PPTX_AVAILABLE:
            raise ImportError("python-pptx is required for PPT parsing")

        self.max_slides = max_slides
        self.min_text_length = min_text_length
        self.financial_keywords = self._load_financial_keywords()
        self.chapter_pattern = re.compile(r'第[一二三四五六七八九十\d]+章.*', re.IGNORECASE)

        # 性能统计
        self.parse_stats = {
            'total_files': 0,
            'successful_parses': 0,
            'failed_parses': 0,
            'total_slides': 0,
            'total_text_length': 0
        }

    def _load_financial_keywords(self) -> Dict[str, List[str]]:
        """加载货币金融学专业关键词"""
        return {
            "货币概念": ["货币", "货币制度", "货币供给", "货币需求", "货币职能", "货币形式", "货币层次"],
            "利率相关": ["利率", "利息", "收益率", "贴现率", "名义利率", "实际利率", "基准利率"],
            "金融市场": ["金融市场", "金融机构", "金融工具", "金融监管", "金融体系", "金融创新"],
            "中央银行": ["中央银行", "央行", "货币政策", "货币工具", "存款准备金", "再贴现"],
            "通货膨胀": ["通货膨胀", "通胀", "物价水平", "购买力", "通货紧缩"],
            "金融体系": ["金融体系", "银行体系", "支付体系", "信用体系", "商业银行", "投资银行"]
        }

    def parse_ppt_safe(self, file_path: str) -> Tuple[Optional[PPTDocument], Optional[str]]:
        """
        安全地解析PPTX文件，包含完整的异常处理

        Args:
            file_path: PPT文件路径

        Returns:
            Tuple[PPTDocument, str]: (解析结果, 错误信息)
        """
        start_time = time.time()

        try:
            # 输入验证
            if not self._validate_input(file_path):
                return None, "输入文件验证失败"

            logger.info(f"开始解析PPT文件: {file_path}")

            # 解析PPT
            presentation = Presentation(file_path)
            file_name = os.path.basename(file_path)

            # 检查幻灯片数量
            total_slides = len(presentation.slides)
            if total_slides > self.max_slides:
                logger.warning(f"幻灯片数量过多 ({total_slides})，将限制处理前 {self.max_slides} 张")
                total_slides = self.max_slides

            # 提取幻灯片内容
            slides_content = []
            failed_slides = 0

            for i in range(min(total_slides, len(presentation.slides))):
                try:
                    slide_content = self._extract_slide_content_safe(presentation.slides[i], i + 1)
                    if slide_content:
                        slides_content.append(slide_content)
                except Exception as e:
                    failed_slides += 1
                    logger.error(f"解析第 {i+1} 张幻灯片失败: {str(e)}")
                    continue

            if not slides_content:
                return None, "未能成功解析任何幻灯片"

            # 提取元数据
            metadata = self._extract_metadata_safe(presentation, file_name, slides_content)

            # 创建文档对象
            parse_time = time.time() - start_time
            document = PPTDocument(
                file_name=file_name,
                file_path=file_path,
                total_slides=len(slides_content),
                slides=slides_content,
                metadata=metadata,
                parse_time=parse_time,
                parse_status="success" if failed_slides == 0 else "partial",
                error_message=f"Failed slides: {failed_slides}" if failed_slides > 0 else ""
            )

            # 更新统计信息
            self._update_stats(document)

            logger.info(f"成功解析PPT: {file_name}, 耗时: {parse_time:.2f}s, 幻灯片: {len(slides_content)}")
            return document, None

        except Exception as e:
            error_msg = f"解析PPT文件失败: {str(e)}"
            logger.error(f"{error_msg}\n{traceback.format_exc()}")
            self.parse_stats['failed_parses'] += 1
            return None, error_msg

    def _validate_input(self, file_path: str) -> bool:
        """验证输入文件"""
        if not file_path:
            logger.error("文件路径为空")
            return False

        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return False

        if not file_path.lower().endswith('.pptx'):
            logger.error(f"文件格式不支持: {file_path}")
            return False

        # 检查文件大小
        try:
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                logger.error(f"文件为空: {file_path}")
                return False
            if file_size > 100 * 1024 * 1024:  # 100MB
                logger.warning(f"文件过大: {file_size / (1024*1024):.1f}MB")
        except Exception as e:
            logger.error(f"无法获取文件大小: {e}")
            return False

        return True

    def _extract_slide_content_safe(self, slide, slide_number: int) -> Optional[SlideContent]:
        """安全地提取单张幻灯片内容"""
        try:
            title = ""
            content = []
            notes = ""
            layout_name = ""
            images = []

            # 提取标题
            title = self._extract_slide_title(slide)

            # 提取内容
            content = self._extract_slide_content_text(slide)

            # 提取备注
            notes = self._extract_slide_notes(slide)

            # 获取布局名称
            layout_name = self._get_slide_layout_name(slide)

            # 提取图片信息
            images = self._extract_slide_images(slide)

            # 内容过滤和清理
            content = self._clean_content(content)

            # 验证内容质量
            if not self._validate_slide_content(title, content):
                logger.warning(f"幻灯片 {slide_number} 内容质量较差，跳过")
                return None

            return SlideContent(
                slide_number=slide_number,
                title=title,
                content=content,
                notes=notes,
                slide_layout=layout_name,
                images=images
            )

        except Exception as e:
            logger.error(f"提取幻灯片 {slide_number} 内容失败: {str(e)}")
            return None

    def _extract_slide_title(self, slide) -> str:
        """提取幻灯片标题"""
        try:
            # 优先查找标题占位符
            for shape in slide.shapes:
                if hasattr(shape, 'placeholder_format') and shape.placeholder_format:
                    if shape.placeholder_format.type == 1:  # 标题占位符
                        return shape.text.strip() if hasattr(shape, 'text') else ""

            # 如果没有找到标题占位符，查找第一个文本框
            for shape in slide.shapes:
                if hasattr(shape, 'text') and shape.text.strip():
                    text = shape.text.strip()
                    # 通常标题比较短，排除过长的文本
                    if len(text) <= 100 and len(text) >= 2:
                        return text

            return ""
        except Exception as e:
            logger.debug(f"提取标题失败: {e}")
            return ""

    def _extract_slide_content_text(self, slide) -> List[str]:
        """提取幻灯片文本内容"""
        content = []
        try:
            for shape in slide.shapes:
                if hasattr(shape, 'text') and shape.text.strip():
                    text = shape.text.strip()
                    if len(text) >= self.min_text_length:
                        content.append(text)
                elif shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                    # 处理组合形状
                    group_content = self._extract_group_shapes(shape)
                    content.extend(group_content)
        except Exception as e:
            logger.debug(f"提取内容失败: {e}")

        return content

    def _extract_group_shapes(self, group_shape) -> List[str]:
        """提取组合形状中的文本"""
        content = []
        try:
            for sub_shape in group_shape.shapes:
                if hasattr(sub_shape, 'text') and sub_shape.text.strip():
                    text = sub_shape.text.strip()
                    if len(text) >= self.min_text_length:
                        content.append(text)
        except Exception as e:
            logger.debug(f"提取组合形状失败: {e}")

        return content

    def _extract_slide_notes(self, slide) -> str:
        """提取幻灯片备注"""
        try:
            if hasattr(slide, 'has_notes_slide') and slide.has_notes_slide:
                notes_slide = slide.notes_slide
                if hasattr(notes_slide, 'notes_text_frame') and notes_slide.notes_text_frame:
                    return notes_slide.notes_text_frame.text.strip()
        except Exception as e:
            logger.debug(f"提取备注失败: {e}")

        return ""

    def _get_slide_layout_name(self, slide) -> str:
        """获取幻灯片布局名称"""
        try:
            if hasattr(slide, 'slide_layout') and slide.slide_layout:
                return slide.slide_layout.name
        except Exception as e:
            logger.debug(f"获取布局名称失败: {e}")

        return ""

    def _extract_slide_images(self, slide) -> List[str]:
        """提取幻灯片图片信息"""
        images = []
        try:
            for shape in slide.shapes:
                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    if hasattr(shape, 'image'):
                        img_info = f"图片: {len(shape.image.blob)} bytes"
                        images.append(img_info)
        except Exception as e:
            logger.debug(f"提取图片信息失败: {e}")

        return images

    def _clean_content(self, content: List[str]) -> List[str]:
        """清理和过滤内容"""
        cleaned = []
        for text in content:
            # 移除多余空白
            text = re.sub(r'\s+', ' ', text).strip()

            # 跳过无意义内容
            if (len(text) < self.min_text_length or
                text.isdigit() or
                text in [' ', '\n', '\t', '']):
                continue

            # 限制单段长度
            if len(text) > 1000:
                text = text[:1000] + "..."
                logger.warning("文本过长，已截断")

            cleaned.append(text)

        return cleaned

    def _validate_slide_content(self, title: str, content: List[str]) -> bool:
        """验证幻灯片内容质量"""
        # 至少要有标题或内容
        if not title and not content:
            return False

        # 检查内容是否过短
        total_text = len(title) + sum(len(c) for c in content)
        if total_text < 10:
            return False

        return True

    def _extract_metadata_safe(self, presentation, file_name: str, slides: List[SlideContent]) -> Dict[str, Any]:
        """安全地提取文档元数据"""
        metadata = {
            "file_name": file_name,
            "title": "",
            "chapter": "",
            "subject_area": "货币金融学",
            "total_slides": len(slides),
            "has_table_of_contents": False,
            "keywords_found": [],
            "parse_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "parser_version": "2.0"
        }

        try:
            # 从文件名推断章节
            if self.chapter_pattern.match(file_name):
                metadata["chapter"] = file_name.replace(".pptx", "")

            # 分析第一张幻灯片获取标题
            if slides:
                first_slide = slides[0]
                if first_slide.title:
                    metadata["title"] = first_slide.title

            # 检测目录
            metadata["has_table_of_contents"] = any(
                "目录" in slide.title or "内容" in slide.title or "outline" in slide.title.lower()
                for slide in slides[:5]  # 只检查前5张
            )

            # 检测关键词
            all_text = " ".join([slide.title] + slide.content for slide in slides)
            keywords_found = self._find_keywords(all_text)
            metadata["keywords_found"] = keywords_found

        except Exception as e:
            logger.error(f"提取元数据失败: {e}")

        return metadata

    def _find_keywords(self, text: str) -> List[Dict[str, str]]:
        """查找关键词"""
        keywords_found = []
        text_lower = text.lower()

        for category, keywords in self.financial_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    keywords_found.append({
                        "category": category,
                        "keyword": keyword
                    })

        return keywords_found

    def _update_stats(self, document: PPTDocument):
        """更新解析统计信息"""
        self.parse_stats['total_files'] += 1
        if document.parse_status == "success":
            self.parse_stats['successful_parses'] += 1
        else:
            self.parse_stats['failed_parses'] += 1

        self.parse_stats['total_slides'] += document.total_slides
        self.parse_stats['total_text_length'] += sum(
            len(slide.title) + sum(len(content) for content in slide.content)
            for slide in document.slides
        )

    def extract_key_concepts_safe(self, document: PPTDocument) -> List[Dict[str, Any]]:
        """安全地提取关键概念"""
        concepts = []

        try:
            for slide in document.slides:
                # 从标题提取概念
                if slide.title and len(slide.title) > 2:
                    concepts.append({
                        "concept": slide.title,
                        "type": "标题概念",
                        "slide_number": slide.slide_number,
                        "context": slide.title,
                        "source": document.file_name,
                        "confidence": 0.9
                    })

                # 从内容中提取概念
                for content_text in slide.content:
                    content_concepts = self._extract_concepts_from_text(
                        content_text, slide.slide_number, document.file_name
                    )
                    concepts.extend(content_concepts)

        except Exception as e:
            logger.error(f"提取关键概念失败: {e}")

        return concepts

    def _extract_concepts_from_text(self, text: str, slide_number: int, source: str) -> List[Dict[str, Any]]:
        """从文本中提取概念"""
        concepts = []

        try:
            # 简单的概念提取逻辑
            if len(text) > 10 and len(text) < 500:
                # 提取冒号前的概念
                if "：" in text:
                    concept = text.split("：")[0].strip()
                    if self._is_valid_concept(concept):
                        concepts.append({
                            "concept": concept,
                            "type": "内容概念",
                            "slide_number": slide_number,
                            "context": text,
                            "source": source,
                            "confidence": 0.7
                        })

                # 提取数字开头的概念
                elif text[0].isdigit() and ("、" in text or "." in text):
                    parts = re.split(r'[、.]', text, 1)
                    if len(parts) > 1:
                        concept = parts[1].strip()
                        if self._is_valid_concept(concept):
                            concepts.append({
                                "concept": concept,
                                "type": "列表概念",
                                "slide_number": slide_number,
                                "context": text,
                                "source": source,
                                "confidence": 0.6
                            })

        except Exception as e:
            logger.debug(f"从文本提取概念失败: {e}")

        return concepts

    def _is_valid_concept(self, concept: str) -> bool:
        """验证概念是否有效"""
        if not concept or len(concept) < 2 or len(concept) > 100:
            return False

        # 排除常见的无效词汇
        invalid_words = ["的", "了", "和", "与", "在", "是", "有", "等", "方面", "主要", "重要", "包括", "各种"]
        if concept in invalid_words:
            return False

        return True

    def save_parsed_data_safe(self, document: PPTDocument, output_path: str) -> bool:
        """安全地保存解析数据"""
        try:
            # 输入验证
            if not document or not output_path:
                logger.error("保存数据时输入参数无效")
                return False

            # 确保输出目录存在
            output_dir = os.path.dirname(output_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)

            # 准备保存数据
            data = {
                "file_name": document.file_name,
                "file_path": document.file_path,
                "total_slides": document.total_slides,
                "parse_time": document.parse_time,
                "parse_status": document.parse_status,
                "error_message": document.error_message,
                "metadata": document.metadata,
                "slides": [asdict(slide) for slide in document.slides],
                "key_concepts": self.extract_key_concepts_safe(document),
                "parse_statistics": self.get_parse_statistics()
            }

            # 保存文件
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.info(f"解析结果已保存到: {output_path}")
            return True

        except Exception as e:
            logger.error(f"保存解析结果失败: {e}")
            return False

    def get_parse_statistics(self) -> Dict[str, Any]:
        """获取解析统计信息"""
        stats = self.parse_stats.copy()
        if stats['total_files'] > 0:
            stats['success_rate'] = stats['successful_parses'] / stats['total_files']
            stats['avg_slides_per_file'] = stats['total_slides'] / stats['total_files']
        else:
            stats['success_rate'] = 0
            stats['avg_slides_per_file'] = 0

        return stats

    def reset_statistics(self):
        """重置统计信息"""
        self.parse_stats = {
            'total_files': 0,
            'successful_parses': 0,
            'failed_parses': 0,
            'total_slides': 0,
            'total_text_length': 0
        }


def main():
    """测试函数"""
    parser = EnhancedMonetaryFinancePPTParser()

    # 测试解析货币金融学PPT
    ppt_path = "../../货币金融学/第2章 货币与货币制度.pptx"
    output_path = "../../data/processed/enhanced_第2章_货币与货币制度.json"

    try:
        print(f"开始解析PPT文件: {ppt_path}")

        document, error = parser.parse_ppt_safe(ppt_path)

        if error:
            print(f"解析失败: {error}")
            return

        # 显示解析结果
        print(f"解析成功!")
        print(f"- 文件名: {document.file_name}")
        print(f"- 总页数: {document.total_slides}")
        print(f"- 解析时间: {document.parse_time:.2f}s")
        print(f"- 解析状态: {document.parse_status}")
        print(f"- 章节: {document.metadata.get('chapter', '未知')}")
        print(f"- 关键词数量: {len(document.metadata.get('keywords_found', []))}")

        # 显示统计信息
        stats = parser.get_parse_statistics()
        print(f"\n解析统计:")
        print(f"- 总文件数: {stats['total_files']}")
        print(f"- 成功解析: {stats['successful_parses']}")
        print(f"- 成功率: {stats['success_rate']:.2%}")

        # 保存解析结果
        if parser.save_parsed_data_safe(document, output_path):
            print(f"解析结果已保存到: {output_path}")

        # 显示关键概念
        concepts = parser.extract_key_concepts_safe(document)
        print(f"\n提取到 {len(concepts)} 个关键概念:")
        for i, concept in enumerate(concepts[:5], 1):  # 只显示前5个
            print(f"{i}. {concept['concept']} ({concept['type']}) - 置信度: {concept['confidence']:.2f}")

    except Exception as e:
        print(f"测试失败: {str(e)}")
        logger.error(f"测试失败: {str(e)}", exc_info=True)


if __name__ == "__main__":
    main()
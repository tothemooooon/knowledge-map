# -*- coding: utf-8 -*-
"""
货币金融学PPT解析模块
用于提取PPTX文件中的文本内容和结构信息
"""

import os
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
import re


@dataclass
class SlideContent:
    """幻灯片内容数据类"""
    slide_number: int
    title: str
    content: List[str]
    notes: str = ""
    slide_layout: str = ""


@dataclass
class PPTDocument:
    """PPT文档数据类"""
    file_name: str
    file_path: str
    total_slides: int
    slides: List[SlideContent]
    metadata: Dict[str, Any]


class MonetaryFinancePPTParser:
    """货币金融学PPT解析器"""

    def __init__(self):
        self.financial_keywords = self._load_financial_keywords()
        self.chapter_pattern = re.compile(r'第[一二三四五六七八九十\d]+章.*')

    def _load_financial_keywords(self) -> Dict[str, List[str]]:
        """加载货币金融学专业关键词"""
        return {
            "货币概念": ["货币", "货币制度", "货币供给", "货币需求", "货币职能"],
            "利率相关": ["利率", "利息", "收益率", "贴现率", "名义利率", "实际利率"],
            "金融市场": ["金融市场", "金融机构", "金融工具", "金融监管"],
            "中央银行": ["中央银行", "央行", "货币政策", "货币工具", "准备金"],
            "通货膨胀": ["通货膨胀", "通胀", "物价水平", "购买力"],
            "金融体系": ["金融体系", "银行体系", "支付体系", "信用体系"]
        }

    def parse_ppt(self, file_path: str) -> PPTDocument:
        """
        解析PPTX文件

        Args:
            file_path: PPT文件路径

        Returns:
            PPTDocument: 解析后的文档对象
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        try:
            presentation = Presentation(file_path)
            file_name = os.path.basename(file_path)

            slides_content = []
            for i, slide in enumerate(presentation.slides, 1):
                slide_content = self._extract_slide_content(slide, i)
                slides_content.append(slide_content)

            metadata = self._extract_metadata(presentation, file_name)

            return PPTDocument(
                file_name=file_name,
                file_path=file_path,
                total_slides=len(slides_content),
                slides=slides_content,
                metadata=metadata
            )

        except Exception as e:
            raise Exception(f"解析PPT文件失败: {str(e)}")

    def _extract_slide_content(self, slide, slide_number: int) -> SlideContent:
        """提取单张幻灯片的内容"""
        title = ""
        content = []
        notes = ""
        layout_name = ""

        # 提取标题
        title_shapes = [shape for shape in slide.shapes
                       if hasattr(shape, "text") and shape.text.strip()]

        if title_shapes:
            title = title_shapes[0].text.strip()

        # 提取内容
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                text = shape.text.strip()
                if text != title:  # 避免重复标题
                    content.append(text)
            elif shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                # 处理组合形状
                for sub_shape in shape.shapes:
                    if hasattr(sub_shape, "text") and sub_shape.text.strip():
                        content.append(sub_shape.text.strip())

        # 提取备注
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()

        # 获取布局名称
        try:
            layout_name = slide.slide_layout.name if slide.slide_layout else ""
        except:
            layout_name = ""

        return SlideContent(
            slide_number=slide_number,
            title=title,
            content=content,
            notes=notes,
            slide_layout=layout_name
        )

    def _extract_metadata(self, presentation, file_name: str) -> Dict[str, Any]:
        """提取文档元数据"""
        metadata = {
            "file_name": file_name,
            "title": "",
            "chapter": "",
            "subject_area": "货币金融学",
            "total_slides": len(presentation.slides),
            "has_table_of_contents": False,
            "keywords_found": []
        }

        # 从文件名推断章节
        if self.chapter_pattern.match(file_name):
            metadata["chapter"] = file_name.replace(".pptx", "")

        # 分析第一张幻灯片获取标题
        if len(presentation.slides) > 0:
            first_slide = presentation.slides[0]
            for shape in first_slide.shapes:
                if hasattr(shape, "text"):
                    text = shape.text.strip()
                    if len(text) > 5 and len(text) < 100:  # 合理的标题长度
                        metadata["title"] = text
                        break

        # 检测关键词
        all_text = ""
        for slide in presentation.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    all_text += shape.text + " "

        keywords_found = []
        for category, keywords in self.financial_keywords.items():
            for keyword in keywords:
                if keyword in all_text:
                    keywords_found.append({"category": category, "keyword": keyword})

        metadata["keywords_found"] = keywords_found

        # 检测目录
        metadata["has_table_of_contents"] = any(
            "目录" in slide.title or "内容" in slide.title
            for slide in [self._extract_slide_content(s, i+1)
                         for i, s in enumerate(presentation.slides)]
        )

        return metadata

    def extract_key_concepts(self, document: PPTDocument) -> List[Dict[str, Any]]:
        """提取关键概念"""
        concepts = []

        for slide in document.slides:
            # 从标题提取概念
            if slide.title and len(slide.title) > 2:
                concepts.append({
                    "concept": slide.title,
                    "type": "标题概念",
                    "slide_number": slide.slide_number,
                    "context": slide.title,
                    "source": document.file_name
                })

            # 从内容中提取概念
            for content_text in slide.content:
                # 简单的概念提取逻辑
                if len(content_text) > 10 and len(content_text) < 200:
                    # 提取冒号前的概念
                    if "：" in content_text:
                        concept = content_text.split("：")[0].strip()
                        if len(concept) > 2 and len(concept) < 50:
                            concepts.append({
                                "concept": concept,
                                "type": "内容概念",
                                "slide_number": slide.slide_number,
                                "context": content_text,
                                "source": document.file_name
                            })

                    # 提取数字开头的概念（如定义、特点等）
                    elif content_text[0].isdigit() and ("、" in content_text or "." in content_text):
                        parts = re.split(r'[、.]', content_text, 1)
                        if len(parts) > 1:
                            concept = parts[1].strip()
                            if len(concept) > 2 and len(concept) < 100:
                                concepts.append({
                                    "concept": concept,
                                    "type": "列表概念",
                                    "slide_number": slide.slide_number,
                                    "context": content_text,
                                    "source": document.file_name
                                })

        return concepts

    def save_parsed_data(self, document: PPTDocument, output_path: str):
        """保存解析后的数据"""
        # 转换为可序列化的格式
        data = {
            "file_name": document.file_name,
            "file_path": document.file_path,
            "total_slides": document.total_slides,
            "metadata": document.metadata,
            "slides": [
                {
                    "slide_number": slide.slide_number,
                    "title": slide.title,
                    "content": slide.content,
                    "notes": slide.notes,
                    "slide_layout": slide.slide_layout
                }
                for slide in document.slides
            ],
            "key_concepts": self.extract_key_concepts(document)
        }

        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # 保存为JSON文件
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"解析结果已保存到: {output_path}")


def main():
    """测试函数"""
    parser = MonetaryFinancePPTParser()

    # 测试解析货币金融学PPT
    ppt_path = "../../货币金融学/第2章 货币与货币制度.pptx"
    output_path = "../../data/processed/第2章_货币与货币制度.json"

    try:
        print(f"开始解析PPT文件: {ppt_path}")
        document = parser.parse_ppt(ppt_path)

        print(f"解析完成:")
        print(f"- 文件名: {document.file_name}")
        print(f"- 总页数: {document.total_slides}")
        print(f"- 章节: {document.metadata.get('chapter', '未知')}")
        print(f"- 关键词数量: {len(document.metadata.get('keywords_found', []))}")

        # 保存解析结果
        parser.save_parsed_data(document, output_path)

        # 显示关键概念
        concepts = parser.extract_key_concepts(document)
        print(f"\n提取到 {len(concepts)} 个关键概念:")
        for i, concept in enumerate(concepts[:10], 1):  # 只显示前10个
            print(f"{i}. {concept['concept']} ({concept['type']})")

    except Exception as e:
        print(f"解析失败: {str(e)}")


if __name__ == "__main__":
    main()
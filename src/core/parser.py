# -*- coding: utf-8 -*-
"""
统一PPT解析器
支持多学科PPT文件的解析和处理
"""

import os
import json
import logging
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, asdict

try:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
except ImportError:
    raise ImportError("python-pptx is required. Please install it with: pip install python-pptx")

import re
import jieba

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@dataclass
class SlideContent:
    """幻灯片内容"""
    slide_number: int
    title: str
    content: List[str]
    notes: str = ""
    slide_layout: str = ""


@dataclass
class PPTDocument:
    """PPT文档"""
    file_name: str
    file_path: str
    subject_area: str
    total_slides: int
    slides: List[SlideContent]
    metadata: Dict[str, Any]
    parse_time: float = 0.0


class UnifiedPPTParser:
    """统一PPT解析器"""

    def __init__(self):
        self.financial_keywords = self._load_financial_keywords()
        self.chapter_pattern = re.compile(r'第[一二三四五六七八九十\d]+章.*', re.IGNORECASE)

        # 多学科关键词
        self.subject_keywords = {
            "货币金融学": {
                "货币概念": ["货币", "货币制度", "货币供给", "货币需求", "货币职能", "货币形式", "货币层次"],
                "利率相关": ["利率", "利息", "收益率", "贴现率", "名义利率", "实际利率"],
                "金融市场": ["金融市场", "金融机构", "金融工具", "金融监管", "金融体系"],
                "中央银行": ["中央银行", "央行", "货币政策", "货币工具"],
                "通货膨胀": ["通货膨胀", "通胀", "物价水平", "购买力"]
            },
            "公司金融": {
                "公司概念": ["公司", "企业", "股份公司", "有限责任公司", "上市公司"],
                "资本结构": ["资本结构", "股权", "债权", "股东权益", "负债"],
                "融资决策": ["融资", "股权融资", "债权融资", "IPO", "配股", "增发"],
                "投资决策": ["投资", "项目投资", "资本预算", "NPV", "IRR", "回收期"],
                "公司治理": ["公司治理", "董事会", "股东大会", "管理层"],
                "价值评估": ["估值", "DCF", "市盈率", "市净率", "现金流折现"]
            }
        }

    def _load_financial_keywords(self) -> Dict[str, List[str]]:
        """加载金融关键词（合并所有学科）"""
        # 从现有文件加载
        financial_terms = [
            # 货币金融学
            "货币", "货币制度", "货币供给", "货币需求", "货币职能", "货币形式", "货币层次",
            "价值尺度", "流通手段", "支付手段", "贮藏手段", "世界货币", "流动性",
            "利率", "利息", "收益率", "贴现率", "名义利率", "实际利率", "基准利率",
            "金融市场", "金融机构", "金融工具", "金融监管", "金融体系", "金融创新",
            "中央银行", "央行", "货币政策", "货币工具", "存款准备金", "再贴现",
            "通货膨胀", "通胀", "物价水平", "购买力", "通货紧缩",

            # 公司金融
            "公司", "企业", "股份公司", "有限责任公司", "上市公司", "股东",
            "资本结构", "股权", "债权", "股东权益", "负债", "资产负债率",
            "融资", "股权融资", "债权融资", "IPO", "配股", "增发", "可转债",
            "投资", "项目投资", "资本预算", "NPV", "IRR", "回收期", "净现值",
            "估值", "DCF", "市盈率", "市净率", "现金流折现", "企业价值",
            "公司治理", "董事会", "股东大会", "管理层", "独立董事"
        ]

        return {"综合": financial_terms}

    def detect_subject_area(self, file_path: str, file_name: str) -> str:
        """检测学科领域"""
        file_path_lower = file_path.lower()
        file_name_lower = file_name.lower()

        # 根据路径判断
        if "公司金融" in file_path_lower or "corporate" in file_path_lower:
            return "公司金融"
        elif "货币金融" in file_path_lower or "monetary" in file_path_lower:
            return "货币金融学"

        # 根据文件名判断
        if "公司" in file_name_lower or "企业" in file_name_lower:
            return "公司金融"
        elif "货币" in file_name_lower:
            return "货币金融学"

        # 默认返回综合
        return "综合金融"

    def parse_ppt(self, file_path: str) -> PPTDocument:
        """解析PPT文件"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        start_time = time.time()

        try:
            presentation = Presentation(file_path)
            file_name = os.path.basename(file_path)
            subject_area = self.detect_subject_area(file_path, file_name)

            slides_content = []
            for i, slide in enumerate(presentation.slides, 1):
                slide_content = self._extract_slide_content(slide, i)
                slides_content.append(slide_content)

            metadata = self._extract_metadata(presentation, file_name, subject_area, slides_content)
            parse_time = time.time() - start_time

            return PPTDocument(
                file_name=file_name,
                file_path=file_path,
                subject_area=subject_area,
                total_slides=len(slides_content),
                slides=slides_content,
                metadata=metadata,
                parse_time=parse_time
            )

        except Exception as e:
            logger.error(f"解析PPT文件失败 {file_path}: {str(e)}")
            raise

    def _extract_slide_content(self, slide, slide_number: int) -> SlideContent:
        """提取幻灯片内容"""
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
                if text != title:
                    content.append(text)
            elif shape.shape_type == MSO_SHAPE_TYPE.GROUP:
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

    def _extract_metadata(self, presentation, file_name: str, subject_area: str, slides: List[SlideContent]) -> Dict[str, Any]:
        """提取文档元数据"""
        metadata = {
            "file_name": file_name,
            "title": "",
            "subject_area": subject_area,
            "total_slides": len(slides),
            "has_table_of_contents": False,
            "keywords_found": [],
            "chapter": "",
            "parse_timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        # 从文件名推断章节
        if self.chapter_pattern.match(file_name):
            metadata["chapter"] = file_name.replace(".pptx", "")

        # 分析第一张幻灯片获取标题
        if len(slides) > 0:
            first_slide = slides[0]
            if first_slide.title:
                metadata["title"] = first_slide.title

        # 检测目录
        metadata["has_table_of_contents"] = any(
            "目录" in slide.title or "内容" in slide.title or "outline" in slide.title.lower()
            for slide in slides[:5]
        )

        # 检测关键词 - 修复语法错误
        all_text = " ".join([
            slide.title + " " + " ".join(slide.content) + " " + slide.notes
            for slide in slides
        ])
        keywords_found = self._find_keywords(all_text, subject_area)
        metadata["keywords_found"] = keywords_found

        return metadata

    def _find_keywords(self, text: str, subject_area: str) -> List[Dict[str, str]]:
        """查找关键词"""
        keywords_found = []
        text_lower = text.lower()

        # 使用对应学科的关键词
        subject_keywords = self.subject_keywords.get(subject_area, self.subject_keywords["货币金融学"])

        for category, keywords in subject_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    keywords_found.append({
                        "category": category,
                        "keyword": keyword
                    })

        return keywords_found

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
                    "source": document.file_name,
                    "subject_area": document.subject_area,
                    "confidence": 0.9
                })

            # 从内容中提取概念
            for content_text in slide.content:
                concepts.extend(self._extract_concepts_from_text(
                    content_text, slide.slide_number, document.file_name, document.subject_area
                ))

        return concepts

    def _extract_concepts_from_text(self, text: str, slide_number: int, source: str, subject_area: str) -> List[Dict[str, Any]]:
        """从文本中提取概念"""
        concepts = []

        # 简单的概念提取逻辑
        if len(text) > 10 and len(text) < 500:
            # 提取冒号前的概念
            if "：" in text:
                concept = text.split("：")[0].strip()
                if len(concept) > 2 and len(concept) < 50:
                    concepts.append({
                        "concept": concept,
                        "type": "内容概念",
                        "slide_number": slide_number,
                        "context": text,
                        "source": source,
                        "subject_area": subject_area,
                        "confidence": 0.7
                    })

            # 提取数字开头的概念
            elif text[0].isdigit() and ("、" in text or "." in text):
                parts = re.split(r'[、.]', text, 1)
                if len(parts) > 1:
                    concept = parts[1].strip()
                    if len(concept) > 2 and len(concept) < 100:
                        concepts.append({
                            "concept": concept,
                            "type": "列表概念",
                            "slide_number": slide_number,
                            "context": text,
                            "source": source,
                            "subject_area": subject_area,
                            "confidence": 0.6
                        })

        return concepts

    def batch_parse_ppts(self, directory: str, max_files: Optional[int] = None) -> List[PPTDocument]:
        """批量解析PPT文件"""
        directory_path = Path(directory)
        if not directory_path.exists():
            raise FileNotFoundError(f"目录不存在: {directory}")

        ppt_files = list(directory_path.glob("*.pptx"))
        ppt_files = [f for f in ppt_files if not f.name.startswith("~$")]

        if max_files:
            ppt_files = ppt_files[:max_files]

        logger.info(f"开始批量解析 {len(ppt_files)} 个PPT文件")

        documents = []
        for ppt_file in ppt_files:
            try:
                document = self.parse_ppt(str(ppt_file))
                documents.append(document)
                logger.info(f"成功解析: {ppt_file.name} ({document.total_slides}页)")
            except Exception as e:
                logger.error(f"解析失败: {ppt_file.name} - {str(e)}")

        return documents

    def save_parsed_data(self, document: PPTDocument, output_path: str):
        """保存解析结果"""
        # 转换为可序列化的格式
        data = {
            "file_name": document.file_name,
            "file_path": document.file_path,
            "subject_area": document.subject_area,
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
            "key_concepts": self.extract_key_concepts(document),
            "parse_time": document.parse_time
        }

        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # 保存为JSON文件
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.info(f"解析结果已保存到: {output_path}")


def main():
    """测试函数"""
    parser = UnifiedPPTParser()

    # 测试解析公司金融PPT
    company_finance_dir = "../../公司金融/ppt/ppt/公司金融学PPT（第三版）"

    if os.path.exists(company_finance_dir):
        print(f"开始解析公司金融PPT: {company_finance_dir}")

        documents = parser.batch_parse_ppts(company_finance_dir, max_files=3)

        print(f"解析完成，共处理 {len(documents)} 个文件")
        for doc in documents:
            print(f"  - {doc.file_name}: {doc.total_slides}页, {doc.subject_area}")

        # 保存结果
        output_dir = "../data/processed"
        for doc in documents:
            output_filename = f"company_finance_{doc.file_name.replace('.pptx', '_parsed.json')}"
            output_path = os.path.join(output_dir, output_filename)
            parser.save_parsed_data(doc, output_path)

        print(f"结果已保存到: {output_dir}")
    else:
        print(f"目录不存在: {company_finance_dir}")


if __name__ == "__main__":
    main()
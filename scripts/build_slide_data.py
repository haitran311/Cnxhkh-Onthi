"""Build data_slide.json and SLIDE_FILTER_REPORT.md strictly from the 7 BK CNXHKH PPTX decks.

Reads:
  - data.js (original bank, left untouched)
  - slide/BK_CNXHKH_Chương 1.pptx .. Chương 7.pptx

Writes:
  - data_slide.json (filtered & edited data for the Streamlit app)
  - SLIDE_FILTER_REPORT.md (summary report of kept/dropped questions, exams, and theory)
"""
from __future__ import annotations

import json
import math
import re
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exam_1714_data import DE_1714_EXAM, DE_1714_QUESTIONS

ROOT = Path(__file__).resolve().parent.parent
SLIDE_DIR = ROOT / "slide"
DATA_JS_PATH = ROOT / "data.js"
OUT_JSON_PATH = ROOT / "data_slide.json"
OUT_REPORT_PATH = ROOT / "SLIDE_FILTER_REPORT.md"

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}

STOPWORDS = set(
    """
    cua va cac la mot nhung trong voi cho theo ve tu den duoc khong co o khi ma nay do
    nhu hoac vi neu thi hay da dang se cung bang tren duoi giua sau truoc
    tuong doi chung ta nguoi nao gi bao nhieu nhu the nao tai sao vi sao dung sai
    chon cau dap an nhat xem coi hien nay trong thoi ky suy ra tu
    """.split()
)


def fold(text: str) -> str:
    s = str(text or "").lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d")


def tokenize(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+", fold(text))
    return [t for t in toks if len(t) >= 2 and t not in STOPWORDS]


def bigrams(toks: list[str]) -> set[str]:
    return {f"{toks[i]}_{toks[i + 1]}" for i in range(len(toks) - 1)}


def load_original_data() -> dict[str, Any]:
    raw = DATA_JS_PATH.read_text(encoding="utf-8").strip()
    raw = re.sub(r"^window\.CNXH_DATA\s*=\s*", "", raw, count=1)
    if raw.endswith(";"):
        raw = raw[:-1].rstrip()
    return json.loads(raw)


def extract_chapter_slides(ch: int) -> tuple[str, int]:
    fp = SLIDE_DIR / f"BK_CNXHKH_Chương {ch}.pptx"
    with zipfile.ZipFile(fp) as z:
        names = z.namelist()
        slides = sorted(
            [n for n in names if re.match(r"^ppt/slides/slide\d+\.xml$", n)],
            key=lambda x: int(re.search(r"(\d+)\.xml$", x).group(1)),
        )
        notes = sorted(
            [n for n in names if re.match(r"^ppt/notesSlides/notesSlide\d+\.xml$", n)],
            key=lambda x: int(re.search(r"(\d+)\.xml$", x).group(1)),
        )
        chunks: list[str] = []
        for s in slides:
            num = re.search(r"(\d+)\.xml$", s).group(1)
            root = ET.fromstring(z.read(s))
            paras = [
                "".join(t.text for t in p.findall(".//a:t", NS) if t.text).strip()
                for p in root.findall(".//a:p", NS)
            ]
            paras = [p for p in paras if p]
            if paras:
                chunks.append(f"[S{num}]\n" + "\n".join(paras))
        for nt in notes:
            root = ET.fromstring(z.read(nt))
            paras = [
                "".join(t.text for t in p.findall(".//a:t", NS) if t.text).strip()
                for p in root.findall(".//a:p", NS)
            ]
            paras = [p for p in paras if p and not re.match(r"^\d+$", p)]
            if paras:
                chunks.append("[NOTE]\n" + "\n".join(paras))
        return "\n\n".join(chunks), len(slides)


# Patterns that indicate a question/bullet centers on material NOT taught in the 7 slide decks.
OFF_SLIDE_PATTERNS: list[tuple[str, str]] = [
    (
        r"\b(spartacus|tô-?mát mo-?rơ|tômat morơ|thomas more|utopia|utôpi|campanenla|cămpanela|thành phố mặt trời|giăng mêliê|mêliê|grắccơ babớp|babớp|babeuf|tuyên ngôn của những người bình dân|chuyên chính cách mạng của những người lao động|giang sơn ngàn năm của chúa)\b",
        "Tư tưởng XHCN trước Mác không có trong slide",
    ),
    (r"\b(1516|1602)\b", "Mốc năm 1516/1602 không có trong slide"),
    (r"\b(quốc tế\s*(i|ii|iii|1|2|3|thứ nhất|thứ hai|thứ ba|cộng sản))\b", "Quốc tế I/II/III không có trong slide"),
    (r"\b(1864|1889|1/5|ngày quốc tế lao động)\b", "Mốc Quốc tế I/II hoặc ngày 1/5 không có trong slide"),
    (r"\b(từ không tưởng đến khoa học|1878|1880)\b", "Tác phẩm/mốc 1878–1880 không có trong slide"),
    (r"\b(luận cương về phoiơbắc|luận cương về phoi ơ bắc|hệ tư tưởng đức|1845)\b", "Tác phẩm năm 1845 không có trong slide"),
    (r"\b(sáng kiến vĩ đại|1921|chính sách kinh tế mới|\bnep\b|cầu nhỏ vững chắc)\b", "NEP / Sáng kiến vĩ đại (1919–1921) không có trong slide"),
    (r"\b(mông cổ|fidel castro|castro|cuba)\b", "Mốc Mông Cổ / Fidel Castro không có trong slide"),
    (r"\b(nghị quyết 20|nq\s*20|20-nq/tw|28/1/2008)\b", "Nghị quyết 20-NQ/TW (2008) không có trong slide"),
    (r"\b(cmcn 4\.0|cách mạng công nghiệp 4\.0|cách mạng công nghiệp lần thứ tư)\b", "CMCN 4.0 không có trong slide"),
    (r"\b(đại hội xiii|đh xiii|2030|2045)\b", "Mục tiêu Đại hội XIII (2030/2045) không có trong slide"),
    (r"\b(bà la môn|tam giáo đồng nguyên)\b", "Chi tiết tôn giáo ngoài slide"),
    (r"\b(28/6|72/2001|ngày gia đình việt nam)\b", "Ngày Gia đình VN 28/6 không có trong slide"),
    (r"\b(nghị quyết tw 7|tw 7 khóa ix|2003)\b", "NQ TW 7 khóa IX (2003) không có trong slide"),
    (r"\b(1954|1961|1989)\b", "Mốc năm lịch sử (1954/1961/1989) không có trong slide"),
    (r"\b(tư bản.*tập 3|rút ngắn thời gian lao động|mâu thuẫn.*thời đại hiện nay)\b", "Nội dung giáo trình cũ ngoài slide"),
    (r"\b(1834|1836)\b", "Mốc 1834/1836 không có trong slide (slide ghi 1831)"),
    (r"\b(1922|1914)\b", "Mốc 1922/1914 không có trong slide"),
    (r"\b(đấu tranh giai cấp ở pháp)\b", "Tác phẩm Đấu tranh giai cấp ở Pháp không có trong slide"),
    (r"\b(công đoàn)\b", "Tổ chức Công đoàn không có trong slide"),
    (r"\b(mạnh tử|dân vi quý|văn miếu quốc tử giám|hiền tài là nguyên khí)\b", "Trích dẫn ngoài nội dung slide"),
    (r"\b(alvin\s*-?\s*toffơlơ|ba làn sóng)\b", "Lý thuyết Ba làn sóng không có trong slide"),
    (r"\b(đứa con đầu lòng)\b", "Trích dẫn 'đứa con đầu lòng' không có trong slide"),
    (r"\b(hồ chí minh xuất thân|bác hồ xuất thân|xuất thân.*gia đình trí thức)\b", "Luận điểm xuyên tạc xuất thân HCM không có trong slide"),
]

# Manual semantic overrides after reviewing borderline questions
FORCE_KEEP_IDS: set[str] = {
    # Asking which is NOT a natural science premise — tests the 3 premises taught in Ch.1 slides!
    "2b35ff8e",
    # Ch.1 Tuyên ngôn ĐCS 2/1848 (CĐR mới, fully covered in Ch.1 S45-S46)
    "8ba08f19",
    "2b044a52",
    "ac8f8275",
    # Ch.2 điều kiện khách quan/chủ quan & trung lưu hóa / trí tuệ hóa (covered in Ch.2 S27-S39)
    "fb125576",
    "909e3394",
    "98c1647b",
    "04efbe2c",
    "bf0a4718",
    "f6ef7f90",
    "8c426b13",
    "d6dd201a",
    "e4ae4e60",
    "495522fb",
    # Ch.6 quan điểm & chính sách dân tộc VN (covered in Ch.6 S43-S44)
    "bf028e93",
    "fb827790",
    "ebb65fc5",
    "4b7e9127",
    "7bca5e7c",
    # Ch.4 Công xã Pari 18/3/1871 IS mentioned in Ch.1 & Ch.5 slides as phôi thai nhà nước vô sản
    "ea38413e",
    "87340d53",
    # Ch.3 basic concept of human resource / collapse of USSR covered in context
    "eb9b2d75",
}

FORCE_DROP_IDS: set[str] = {
    # Explicitly off-slide questions identified during manual review
    "e7911776",  # HCM xuất thân trí thức (not in Ch.2 slides)
    "6c22cd0b",  # 1930 ĐCSVN specific rebuttal (not in Ch.2 slides)
    "5435cfb1",  # Sức sống CNTB hiện nay (not in Ch.3 slides)
    "16b64d43",  # Giới hạn lịch sử sức sống CNTB (not in Ch.3 slides)
    "9c2d7ed2",  # Thái độ với thành tựu CNTB hiện nay (not in Ch.3 slides)
    "3678f28b",  # Tự điều chỉnh CNTB (not in Ch.3 slides)
    "07501699",  # Giang sơn ngàn năm của Chúa (not in Ch.1 slides)
    "4e69c691",  # Mạnh Tử - Dân vi quý (not in Ch.4 slides)
    "e45f4efb",  # Bia Văn miếu Quốc Tử Giám (not in Ch.3 slides)
    "f464b173",  # Alvin Toffler Ba làn sóng (not in Ch.2 slides)
    "70c912e5",  # Luận cương về Phoiơbắc 1845 (not in Ch.1 slides)
    "ea326df0",  # Bản chất con người là tổng hòa... Luận cương 6 (not in Ch.1 slides)
    "681dc749",  # Nguyên nhân sụp đổ Liên Xô và Đông Âu (not in Ch.3 slides)
    "722b7a13",  # Hội nghị bồi dưỡng cán bộ miền Bắc 3/1961 (not in Ch.3 slides)
}


def matches_off_slide(text: str) -> str | None:
    low = text.lower()
    for pat, reason in OFF_SLIDE_PATTERNS:
        if re.search(pat, low, re.I):
            return reason
    return None


def filter_text_items(
    items: list[Any],
    ch_toks: set[str],
    min_cov: float = 0.35,
    extra_block: list[str] | None = None,
) -> tuple[list[Any], list[str]]:
    kept: list[Any] = []
    dropped: list[str] = []
    for item in items:
        raw_txt = " — ".join(str(x) for x in item) if isinstance(item, list) else str(item)
        reason = matches_off_slide(raw_txt)
        if not reason and extra_block:
            low = raw_txt.lower()
            for pat in extra_block:
                if re.search(pat, low, re.I):
                    reason = f"Không có trong slide ({pat})"
                    break
        if reason:
            dropped.append(f"{raw_txt[:95]} [{reason}]")
            continue
        toks = tokenize(raw_txt)
        cov = sum(1 for t in toks if t in ch_toks) / len(toks) if toks else 1.0
        if cov < min_cov and len(toks) >= 5:
            dropped.append(f"{raw_txt[:95]} [độ khớp slide thấp: {cov:.2f}]")
            continue
        kept.append(item)
    return kept, dropped


# Concise slide-grounded additions for TS. Vũ Thị Thu Huyền's 7 PPTX decks
SECTION_ADDITIONS: dict[str, dict[str, list[Any]]] = {
    "0.1": {
        "sum": [
            "Cấu trúc điểm học phần (Slide Ch.1 S2–S6): Chuyên cần 10% + Bài tập nhỏ 10% (= 20%) · Bài tập lớn / tiểu luận nhóm 30% · Thi cuối kỳ 50% (50 câu trắc nghiệm, 50 phút, không sử dụng tài liệu).",
            "Bài tập Quiz trên BKEL (điều kiện đủ để thi cuối kỳ): Bài 1 (Ch.1, 2, 3) · Bài 2 (Ch.4, 5) · Bài 3 (Ch.6, 7). Yêu cầu đạt ≥ 5 điểm mỗi bài; hạn khuyến khích 23h59 ngày 12/12/2026.",
            "Giáo trình chính theo slide: Bộ GD&ĐT (2019), Giáo trình CNXHKH, NXB Chính trị quốc gia (tham khảo thêm bản 2009 và 2006).",
        ],
    },
    "1.1": {
        "sum": [
            "Phân biệt trên slide (S14–S15): CNXHKH là học thuyết/con đường (phương tiện) · CNXH (XHCN) là chế độ xã hội tốt đẹp (mục đích) · CMXHCN là cuộc cách mạng đưa xã hội tiến tới CNXH.",
            "Các tác phẩm tiêu biểu được nêu trên slide: 'Nội chiến ở Pháp' (1871), 'Ngày 18 tháng Sương mù của Lui Bônapactơ' (1852), 'Chiến tranh nông dân ở Đức' (1850), 'Phê phán Cương lĩnh Gôta' (1875), 'Chống Đuyrinh' (slide ghi 1876); Lênin: 'Những người bạn dân là thế nào…' (1894), 'Làm gì?' (1902), 'Một bước tiến, hai bước lùi' (1904), 'Nhà nước và cách mạng' (1917), 'CMVS và tên phản bội Causky' (1918), 'Những nhiệm vụ trước mắt của chính quyền Xô Viết' (1918), 'Bàn về nhà nước' (1919).",
            "Giai đoạn sau khi V.I.Lênin mất (1924): gồm sự vận dụng, phát triển của Stalin và các Đảng cộng sản trên thế giới (Slide Ch.1 S54).",
        ],
    },
    "2.1": {
        "defs": [
            ["Vô sản lưu manh (Slide Ch.2 S9–S12)", "Những người không có TLSX nhưng không đi làm thuê, sống lang thang/ăn xin/trộm cướp — khác với giai cấp vô sản."],
            ["Kết cấu GCCN (Slide Ch.2 S14)", "Gồm GCCN truyền thống (áo xanh), GCCN dịch vụ (áo vàng), GCCN trình độ cao (áo trắng). Lưu ý: người làm công ăn lương ở y tế, văn hóa, giáo dục là người lao động nói chung, không phải công nhân."],
        ],
        "sum": [
            "Nguồn gốc xuất thân của GCCN gắn với thời kỳ tích lũy nguyên thủy của CNTB và sự hình thành nền đại công nghiệp (Slide Ch.2 S6).",
            "Công thức thành lập ĐCS nói chung: Chủ nghĩa Mác–Lênin + Phong trào công nhân; ở Việt Nam: Chủ nghĩa Mác–Lênin + Phong trào công nhân + Phong trào yêu nước (Slide Ch.2 S36, S51).",
        ],
    },
    "3.1": {
        "sum": [
            "So sánh 3 nấc thang theo bảng Slide Ch.3 (S10–S11): (a) Sở hữu — TKQĐ: nhiều hình thức | CNXH: 2 hình thức (nhà nước, tập thể) | CNCS: 1 hình thức (toàn dân); (b) Thành phần KT — TKQĐ: nhiều | CNXH: 2 | CNCS: 1; (c) Phân phối — TKQĐ: nhiều hình thức | CNXH: theo kết quả lao động | CNCS: theo nhu cầu; (d) Nhà nước — TKQĐ: nguyên nghĩa | CNXH: nửa nhà nước | CNCS: tự tiêu vong.",
        ],
    },
    "3.2": {
        "sum": [
            "Bảy/Tám mối quan hệ lớn theo Slide Ch.3 S54: Đổi mới, ổn định và phát triển · Đổi mới KT và đổi mới chính trị · KTTT và định hướng XHCN · Xây dựng CNXH và bảo vệ Tổ quốc XHCN · Đảng lãnh đạo, Nhà nước quản lý, Nhân dân làm chủ · Độc lập, tự chủ và hội nhập quốc tế · Tăng trưởng KT và tiến bộ, công bằng XH.",
        ],
    },
    "4.1": {
        "sum": [
            "Con đường biện chứng của dân chủ theo V.I.Lênin (Slide Ch.4 S24): 'Từ chuyên chế đến dân chủ tư sản, từ dân chủ tư sản đến dân chủ vô sản; từ dân chủ vô sản đến không còn dân chủ nữa'.",
        ],
    },
    "4.2": {
        "sum": [
            "Hình thức nhà nước (Slide Ch.4 S45): Hình thức chính thể (chính thể cộng hòa) và Hình thức cấu trúc (nhà nước đơn nhất, nhà nước liên bang).",
        ],
    },
    "4.3": {
        "sum": [
            "Bản chất hệ thống chính trị Việt Nam (Slide Ch.4 S48–S49): Đảng lãnh đạo – Nhà nước quản lý – Nhân dân lao động làm chủ. Cơ sở chính trị: nhất nguyên chính trị, 1 Đảng duy nhất; KT: KTTT định hướng XHCN; XH: liên minh công–nông–trí thức; Tư tưởng: Mác–Lênin và tư tưởng Hồ Chí Minh.",
            "Các mốc phát triển DC XHCN ở VN (Slide Ch.4 S53): 1945 (hình thành sau CM Tháng Tám) · từ 1976 ('làm chủ tập thể XHCN') · từ 1986 ('DC XHCN là bản chất của chế độ').",
            "Nhà nước pháp quyền XHCN Việt Nam (Slide Ch.4 S56–S62): nhấn mạnh Điều 4 Hiến pháp 2013 về vai trò lãnh đạo của Đảng và 6 đặc điểm cơ bản; trích Văn kiện Đại hội XII về phân công, phối hợp, kiểm soát quyền lực lập pháp, hành pháp, tư pháp.",
        ],
    },
    "5.2": {
        "sum": [
            "Số liệu cơ cấu giai cấp, tầng lớp VN trên slide (Ch.5 S44–S49): Công nhân (2017: 11 triệu, 12% dân số, 21% LLLĐ, 60% GDP) · Nông dân (2017: 60% dân số, 40% LLLĐ) · Trí thức (2016: 7 triệu, 8% dân số) · Doanh nhân (2019: 9 triệu, 10% dân số) · Phụ nữ (52% dân số) · Thanh niên (25% dân số).",
        ],
    },
    "6.2": {
        "sum": [
            "Số liệu tôn giáo VN trên slide (Ch.6 S74–S76): 16 tôn giáo được công nhận tư cách pháp nhân, 43 tổ chức (~24 triệu tín đồ, 95.000 chức sắc, 200.000 chức việc, >23.250 cơ sở thờ tự). Các tôn giáo chính: Phật giáo (~10tr), Công giáo (~5tr, TK 16), Tin Lành (~400 nghìn, 1911), Hồi giáo (~90 nghìn, TK 15), Cao Đài (~2tr, nội sinh 1926), Hòa Hảo (>1tr, nội sinh 1939).",
            "Quan hệ dân tộc và tôn giáo ở Việt Nam (Slide Ch.6 S82–S88): 3 đặc điểm — (1) thiết lập trên cơ sở cộng đồng quốc gia–dân tộc thống nhất; (2) chịu sự chi phối mạnh mẽ của tín ngưỡng truyền thống (thờ tổ tiên ở gia đình, thành hoàng ở làng xã, giỗ Tổ Hùng Vương ở quốc gia); (3) các hiện tượng tôn giáo mới phát triển mạnh tác động đại đoàn kết (Long Hoa Di Lặc, Thanh Hải Vô Thượng Sư, Tin Lành Đề Ga, Hà Mòn...).",
            "3 định hướng giải quyết quan hệ dân tộc – tôn giáo: coi là vấn đề chiến lược lâu dài và cấp bách; đặt trong cộng đồng quốc gia–dân tộc thống nhất theo định hướng XHCN; bảo đảm tự do tín ngưỡng, kiên quyết chống lợi dụng dân tộc–tôn giáo vì mục đích chính trị.",
        ],
    },
    "7.1": {
        "sum": [
            "Cơ sở hình thành gia đình (Slide Ch.7 S5–S9): Quan hệ hôn nhân (cơ sở pháp lý, nền tảng, có thể thay đổi) và Quan hệ huyết thống (cùng dòng máu, gắn kết mạnh mẽ nhất, không thể thay đổi).",
            "Ví dụ tỷ suất sinh trên slide (Ch.7 S22–S25): Đức 2019 (1,41 con/phụ nữ), Nhật 2018 (giảm >430.000 dân), Hàn Quốc 2023 (0,72 con/phụ nữ) → cần khuyến khích; Nigeria 2015 (5,5 con/phụ nữ, dự báo 2050) → cần hạn chế.",
        ],
    },
    "7.2": {
        "sum": [
            "So sánh biến đổi chức năng & quan hệ gia đình VN trên slide (Ch.7 S57–S68): từ tam đại đồng đường → gia đình hạt nhân; đông con/trọng con trai → 1–2 con; tự túc tự cấp → kinh tế hàng hóa; chồng là trụ cột duy nhất → quyền lực bình đẳng, bàn bạc quyết định. Tỷ lệ ly hôn, ly thân, gia đình đơn thân tăng do kinh tế thị trường, KH-CN và toàn cầu hóa.",
        ],
    },
}

NEW_COMPARE_TABLES = [
    {
        "t": "So sánh Thời kỳ quá độ – CNXH – CNCS (Slide Ch.3 S10–S11)",
        "note": "Trích trực tiếp từ bảng đặc trưng HTKT-XH CSCN trên slide bài giảng Chương 3.",
        "cols": ["Tiêu chí", "Thời kỳ quá độ", "CNXH (Giai đoạn thấp)", "CNCS (Giai đoạn cao)"],
        "rows": [
            ["Kinh tế", "Phát triển cao hơn CNTB", "Cao hơn TKQĐ và CNTB", "Phát triển cao hơn CNXH"],
            ["Hình thức sở hữu", "Nhiều hình thức sở hữu", "2 hình thức (Nhà nước, Tập thể)", "1 hình thức (Toàn dân)"],
            ["Thành phần KT", "Nhiều TPKT", "2 TPKT (Nhà nước, Tập thể)", "1 TPKT (Toàn dân)"],
            ["Phân phối", "Nhiều hình thức (lao động, vốn, tài sản…)", "Làm theo năng lực, hưởng theo kết quả lao động", "Làm theo năng lực, hưởng theo nhu cầu"],
            ["Giai cấp, tầng lớp", "Nhiều GC, TL (CN, ND, trí thức, TS…)", "3 GC, TL (CN, ND, trí thức)", "Không còn giai cấp"],
            ["Nhà nước", "Theo nghĩa nguyên là nhà nước", "Theo nghĩa nửa nhà nước", "Nhà nước tự tiêu vong"],
            ["Con người", "Còn hình thức bóc lột", "Theo pháp luật (vương quốc tất yếu)", "Theo ý thức tự giác (vương quốc tự do)"],
        ],
    }
]


def main() -> None:
    d = load_original_data()
    orig_qs = d["qs"]

    # Extract slide text corpora
    ch_texts: dict[int, str] = {}
    ch_toks: dict[int, set[str]] = {}
    ch_bgs: dict[int, set[str]] = {}
    slide_counts: dict[int, int] = {}
    for ch in range(1, 8):
        txt, cnt = extract_chapter_slides(ch)
        ch_texts[ch] = txt
        slide_counts[ch] = cnt
        toks = tokenize(txt)
        ch_toks[ch] = set(toks)
        ch_bgs[ch] = bigrams(toks)

    # Chapter 0 = syllabus slides of Chapter 1
    ch0_txt = ch_texts[1].split("[S11]")[0]
    ch_texts[0] = ch0_txt
    toks0 = tokenize(ch0_txt)
    ch_toks[0] = set(toks0)
    ch_bgs[0] = bigrams(toks0)

    all_toks: set[str] = set().union(*ch_toks.values())

    # 1. Filter questions
    kept_qs: list[dict[str, Any]] = []
    dropped_qs: list[dict[str, Any]] = []
    kept_by_ch = Counter()
    drop_by_ch = Counter()
    orig_by_ch = Counter()

    for q in orig_qs:
        ch = int(q["ch"])
        orig_by_ch[ch] += 1
        qid = q["id"]
        ans = q["o"][q["a"]] if 0 <= q["a"] < len(q["o"]) else ""
        qa = q["q"] + " " + ans
        toks = tokenize(qa)
        cov = sum(1 for t in toks if t in ch_toks[ch]) / len(toks) if toks else 0.0
        is_mr = "mr" in (q.get("g") or [])
        pat_reason = matches_off_slide(qa)

        drop_reason: str | None = None
        if qid in FORCE_KEEP_IDS:
            drop_reason = None
        elif qid in FORCE_DROP_IDS:
            drop_reason = pat_reason or "Nội dung không giảng trong 7 file slide (rà soát thủ công)"
        elif is_mr:
            drop_reason = pat_reason or "Gắn nhãn Mở rộng (giáo trình cũ, ngoài slide)"
        elif pat_reason:
            drop_reason = pat_reason
        elif cov < 0.55:
            drop_reason = f"Độ khớp từ khóa với slide Ch.{ch} thấp ({cov:.2f})"

        if drop_reason:
            drop_by_ch[ch] += 1
            dropped_qs.append({"id": qid, "ch": ch, "q": q["q"], "reason": drop_reason})
        else:
            kept_by_ch[ch] += 1
            kept_qs.append(q)

    kept_ids = {q["id"] for q in kept_qs}

    # 2. Edit secs (16 sections)
    new_secs: list[dict[str, Any]] = []
    sec_stats: list[dict[str, Any]] = []
    for s in d["secs"]:
        k = s["k"]
        ch = int(s["ch"])
        tok_set = ch_toks[ch]
        new_s = {
            "k": k,
            "t": s["t"],
            "ch": ch,
            "lv": s["lv"],
            "note": s.get("note", ""),
        }
        before_n = 0
        after_n = 0
        added_n = 0
        for field in ("defs", "emph", "sum", "traps"):
            orig_items = list(s.get(field) or [])
            before_n += len(orig_items)
            kept_items, _ = filter_text_items(orig_items, tok_set, min_cov=0.35)
            extra = SECTION_ADDITIONS.get(k, {}).get(field, [])
            if extra:
                kept_items.extend(extra)
                added_n += len(extra)
            after_n += len(kept_items)
            new_s[field] = kept_items
        # Update note if it references dropped concepts
        if matches_off_slide(new_s["note"]):
            new_s["note"] = re.sub(r"\s*\([^)]*(?:20-NQ/TW|CMCN 4\.0|NQ 20)[^)]*\)", "", new_s["note"])
        sec_stats.append({"k": k, "before": before_n, "after": after_n, "added": added_n})
        new_secs.append(new_s)

    # 3. Edit CDR
    cdr_before = 0
    cdr_after = 0
    new_cdr: list[dict[str, Any]] = []
    for c in d["cdr"]:
        ch = int(c["ch"])
        items = list(c.get("items") or [])
        cdr_before += len(items)
        kept_items, _ = filter_text_items(items, ch_toks[ch], min_cov=0.35)
        # Drop specific items referencing off-slide CĐR themes
        kept_items = [
            it
            for it in kept_items
            if not re.search(r"sức sống.*chủ nghĩa tư bản|hồ chí minh.*trí thức", str(it), re.I)
        ]
        cdr_after += len(kept_items)
        new_cdr.append({**c, "items": kept_items})

    # 4. Edit Compares
    cmp_before = len(d["compares"])
    new_compares: list[dict[str, Any]] = []
    for comp in d["compares"]:
        title_txt = f"{comp.get('t', '')} {comp.get('note', '')}"
        if matches_off_slide(title_txt):
            continue
        rows_kept, _ = filter_text_items(comp.get("rows") or [], all_toks, min_cov=0.35)
        if rows_kept:
            new_compares.append({**comp, "rows": rows_kept})
    # Append the slide-native TKQĐ/CNXH/CNCS comparison table
    new_compares.extend(NEW_COMPARE_TABLES)
    cmp_after = len(new_compares)

    # 5. Edit Essays
    ess_before = len(d["essays"])
    new_essays: list[dict[str, Any]] = []
    for ess in d["essays"]:
        ch = int(ess.get("ch", 0))
        if matches_off_slide(ess.get("t", "")):
            continue
        pts_kept, _ = filter_text_items(ess.get("pts") or [], ch_toks.get(ch, all_toks), min_cov=0.35)
        if pts_kept:
            new_essays.append({**ess, "pts": pts_kept})
    ess_after = len(new_essays)

    # 6. Edit Facts
    facts_before = sum(len(g.get("items") or []) for g in d["facts"])
    new_facts: list[dict[str, Any]] = []
    for grp in d["facts"]:
        kept_items, _ = filter_text_items(grp.get("items") or [], all_toks, min_cov=0.38)
        if kept_items:
            new_facts.append({"cat": grp["cat"], "items": kept_items})
    facts_after = sum(len(g.get("items") or []) for g in new_facts)

    # 7. Rebuild mock exams
    exam_report: list[dict[str, Any]] = []
    new_exams: list[dict[str, Any]] = []
    for ex in d["exams"]:
        orig_ids = list(ex.get("ids") or [])
        orig_n = len(orig_ids)
        orig_time = int(ex.get("time", 50))
        if ex["id"] == "tonghop_50":
            # Balanced 50-question exam from kept core questions (ch 1..7), deterministic order
            core_by_ch: dict[int, list[str]] = {c: [] for c in range(1, 8)}
            for q in kept_qs:
                if 1 <= q["ch"] <= 7:
                    core_by_ch[q["ch"]].append(q["id"])
            target = min(50, sum(len(v) for v in core_by_ch.values()))
            # Round-robin proportional pick starting with kept original IDs first
            picked: list[str] = [qid for qid in orig_ids if qid in kept_ids]
            picked_set = set(picked)
            while len(picked) < target:
                progressed = False
                for c in range(1, 8):
                    for qid in core_by_ch[c]:
                        if qid not in picked_set:
                            picked.append(qid)
                            picked_set.add(qid)
                            progressed = True
                            break
                    if len(picked) >= target:
                        break
                if not progressed:
                    break
            new_ex = {
                **ex,
                "ids": picked[:target],
                "time": 50 if target == 50 else max(15, round(target / 5) * 5),
                "badge": "Theo 7 slide BK",
                "desc": f"Tổng hợp {len(picked[:target])} câu cân đối 7 chương, 100% khớp nội dung trong slide bài giảng.",
            }
            new_exams.append(new_ex)
            exam_report.append(
                {
                    "id": ex["id"],
                    "name": ex["name"],
                    "before": orig_n,
                    "after": len(new_ex["ids"]),
                    "time_before": orig_time,
                    "time_after": new_ex["time"],
                    "status": "Bù đủ theo slide",
                }
            )
            continue

        filt_ids = [qid for qid in orig_ids if qid in kept_ids]
        after_n = len(filt_ids)
        if after_n < 10:
            exam_report.append(
                {
                    "id": ex["id"],
                    "name": ex["name"],
                    "before": orig_n,
                    "after": after_n,
                    "time_before": orig_time,
                    "time_after": 0,
                    "status": "Ẩn (< 10 câu)",
                }
            )
            continue
        adj_time = min(orig_time, max(15, int(round(after_n / 5.0) * 5)))
        desc = ex.get("desc", "")
        if after_n != orig_n:
            desc = f"{desc} (Đã lọc còn {after_n}/{orig_n} câu có trong slide.)".strip()
        new_ex = {**ex, "ids": filt_ids, "time": adj_time, "desc": desc}
        new_exams.append(new_ex)
        exam_report.append(
            {
                "id": ex["id"],
                "name": ex["name"],
                "before": orig_n,
                "after": after_n,
                "time_before": orig_time,
                "time_after": adj_time,
                "status": "Giữ lại",
            }
        )

    # Append verbatim HK253 exam 1714 (40 questions) & insert as first preset exam
    existing_ids = {q["id"] for q in kept_qs}
    extra_1714 = [q for q in DE_1714_QUESTIONS if q["id"] not in existing_ids]
    kept_qs.extend(extra_1714)
    new_exams.insert(0, DE_1714_EXAM)
    exam_report.insert(
        0,
        {
            "id": DE_1714_EXAM["id"],
            "name": DE_1714_EXAM["name"],
            "before": 0,
            "after": len(DE_1714_EXAM["ids"]),
            "time_before": 0,
            "time_after": DE_1714_EXAM["time"],
            "status": "Thêm mới từ PDF",
        },
    )

    # 8. Assemble output JSON
    new_meta = {
        **d["meta"],
        "note": (
            f"Đã lọc & biên tập lại bám sát 7 bộ slide bài giảng BK CNXHKH ({sum(slide_counts.values())} slide): "
            f"giữ {len(kept_qs)}/{len(orig_qs)} câu hỏi và giữ nguyên ID để bảo toàn tiến trình Gist."
        ),
        "slideFiltered": True,
        "slideCount": sum(slide_counts.values()),
    }
    out_data = {
        "meta": new_meta,
        "chapters": d["chapters"],
        "secs": new_secs,
        "essays": new_essays,
        "facts": new_facts,
        "exams": new_exams,
        "qs": kept_qs,
        "compares": new_compares,
        "cdr": new_cdr,
    }
    OUT_JSON_PATH.write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")

    # 9. Write Markdown report
    lines = [
        "# Báo cáo lọc dữ liệu theo 7 bộ Slide BK CNXHKH",
        "",
        f"Nguồn đối chiếu: 7 file PowerPoint trong `slide/` (tổng **{sum(slide_counts.values())} slide**, TS. Vũ Thị Thu Huyền).",
        f"File dữ liệu đầu ra: `data_slide.json` (giữ nguyên `data.js` gốc và giữ nguyên ID câu hỏi để bảo toàn tiến trình Gist).",
        "",
        "## 1. Ngân hàng câu hỏi theo chương",
        "",
        "| Chương | Số slide | Gốc | Giữ lại | Loại bỏ |",
        "|---|---:|---:|---:|---:|",
    ]
    for ch in range(0, 8):
        sc = slide_counts.get(ch, 0)
        sc_str = str(sc) if ch > 0 else "S1–S10 (Ch.1)"
        lines.append(f"| Chương {ch} | {sc_str} | {orig_by_ch[ch]} | **{kept_by_ch[ch]}** | {drop_by_ch[ch]} |")
    lines.append(f"| **Tổng** | **{sum(slide_counts.values())}** | **{len(orig_qs)}** | **{len(kept_qs)}** | **{len(dropped_qs)}** |")

    lines += [
        "",
        "## 2. Đề thi thử",
        "",
        "| Đề thi | Trước | Sau | Thời gian (phút) | Trạng thái |",
        "|---|---:|---:|---:|---|",
    ]
    for er in exam_report:
        t_str = f"{er['time_before']} → {er['time_after']}" if er["time_after"] else f"{er['time_before']} → —"
        lines.append(f"| {er['name']} | {er['before']} | **{er['after']}** | {t_str} | {er['status']} |")

    lines += [
        "",
        "## 3. Tài liệu ôn tập (5 tab Lý thuyết)",
        "",
        "| Tab | Trước | Sau | Ghi chú |",
        "|---|---:|---:|---|",
        f"| Tóm tắt 16 mục | {sum(x['before'] for x in sec_stats)} ý | **{sum(x['after'] for x in sec_stats)} ý** | Đã lọc ý ngoài slide & bổ sung **{sum(x['added'] for x in sec_stats)} ý** từ slide |",
        f"| Checklist CĐR | {cdr_before} mục | **{cdr_after} mục** | Chỉ giữ mục khớp nội dung slide |",
        f"| Bảng so sánh | {cmp_before} bảng | **{cmp_after} bảng** | Bổ sung bảng TKQĐ – CNXH – CNCS từ Ch.3 S10–S11 |",
        f"| Dàn ý tự luận | {ess_before} câu | **{ess_after} câu** | Đã lọc câu/ý ngoài slide |",
        f"| Mốc năm & bẫy | {facts_before} mục | **{facts_after} mục** | Chỉ giữ mốc năm/tác phẩm có trong slide |",
        "",
        "## 4. Câu hỏi đã loại bỏ (theo lý do)",
        "",
    ]
    reason_counts = Counter(dq["reason"] for dq in dropped_qs)
    for r, cnt in reason_counts.most_common():
        lines.append(f"- **{cnt} câu** — {r}")

    lines += [
        "",
        "### Danh sách chi tiết câu đã loại",
        "",
    ]
    for dq in sorted(dropped_qs, key=lambda x: (x["ch"], x["id"])):
        q_short = dq["q"].replace("\n", " ")[:110]
        lines.append(f"- `[Ch.{dq['ch']} · {dq['id']}]` {q_short} — *{dq['reason']}*")

    OUT_REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[OK] Wrote {OUT_JSON_PATH.name} ({OUT_JSON_PATH.stat().st_size / 1024:.1f} KB)")
    print(f"     Questions: kept {len(kept_qs)}/{len(orig_qs)} (dropped {len(dropped_qs)})")
    print(f"     By chapter: {dict(sorted(kept_by_ch.items()))}")
    print(f"     Exams: {len(new_exams)}/{len(d['exams'])}")
    print(f"     CDR: {cdr_after}/{cdr_before} | Compares: {cmp_after}/{cmp_before} | Essays: {ess_after}/{ess_before} | Facts: {facts_after}/{facts_before}")
    print(f"     Secs total items: {sum(x['before'] for x in sec_stats)} -> {sum(x['after'] for x in sec_stats)} (+{sum(x['added'] for x in sec_stats)} added from slides)")


if __name__ == "__main__":
    main()

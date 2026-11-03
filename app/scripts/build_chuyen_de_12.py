#!/usr/bin/env python3
"""Build the practice document "Chuyên đề 12 – Một số bài toán nâng cao" for the exam library.

Source: Kì thi Toán Quốc tế Kangaroo – Các chuyên đề chọn lọc, Cấp độ 1, pages 116–128
(5 worked examples, 31 exercises, answer key and solutions). The text is re-typeset;
figures that cannot be redrawn faithfully are cropped from photos of the book and kept in
scripts/assets/chuyen-de-12/.

Steps:
  1. render an A4 HTML document,
  2. print it to PDF with headless Chrome/Edge,
  3. extract the text of every page (PyMuPDF) for library search and render a cover,
  4. add/replace the document in public/exams/index.json.

Run (from app/): python scripts/build_chuyen_de_12.py
Requires: Chrome or Edge, PyMuPDF, Pillow.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import io
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "scripts/assets/chuyen-de-12"
EXAMS = ROOT / "public/exams"
INDEX = EXAMS / "index.json"
DOC_ID = "chuyen-de-12-bai-toan-nang-cao"
TITLE = "Chuyên đề 12 · Một số bài toán nâng cao"
SOURCE = "Kì thi Toán Quốc tế Kangaroo – Các chuyên đề chọn lọc, Cấp độ 1 (tr. 116–128)"
LETTERS = "ABCDE"
BROWSERS = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def img(name, width_mm):
    data = base64.b64encode((ASSETS / f"{name}.png").read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" style="width:{width_mm}mm" alt="Hình minh họa">'


def svg_grid(rows, cols, labels, cell=34):
    w, h = cols * cell, rows * cell
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w + 4}" height="{h + 4}" viewBox="-2 -2 {w + 4} {h + 4}">']
    for r in range(rows):
        for c in range(cols):
            out.append(f'<rect x="{c * cell}" y="{r * cell}" width="{cell}" height="{cell}" fill="#fff" stroke="#111" stroke-width="1.6"/>')
            label = labels.get((r, c), "")
            if label:
                out.append(f'<text x="{c * cell + cell / 2}" y="{r * cell + cell / 2 + 6}" font-size="17" text-anchor="middle" '
                           f'font-family="Times New Roman, serif">{label}</text>')
    out.append("</svg>")
    return "".join(out)


def svg_cards(top, bottom):
    w, g = 30, 4
    width = max(len(top), len(bottom)) * (w + g) + 30
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{2 * w + 40}">']
    for row, word in enumerate((top, bottom)):
        x0 = 4 + (16 if row else 0)
        y = 4 + row * (w + 30)
        for k, ch in enumerate(word):
            x = x0 + k * (w + g)
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{w}" fill="#fff" stroke="#111" stroke-width="1.6"/>')
            out.append(f'<text x="{x + w / 2}" y="{y + w / 2 + 6}" font-size="17" text-anchor="middle" font-family="Times New Roman, serif">{ch}</text>')
    out.append("</svg>")
    return "".join(out)


def svg_rect30():
    k = 12  # 1 cm = k px; grey square 9, two small 3, one medium 6
    sq = [(0, 0, 9, True), (9, 0, 3, False), (12, 0, 3, False), (9, 3, 6, False)]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{15 * k + 4}" height="{9 * k + 4}" viewBox="-2 -2 {15 * k + 4} {9 * k + 4}">']
    for x, y, s, grey in sq:
        out.append(f'<rect x="{x * k}" y="{y * k}" width="{s * k}" height="{s * k}" fill="{"#444" if grey else "#fff"}" stroke="#111" stroke-width="1.6"/>')
    out.append("</svg>")
    return "".join(out)


UNKNOWN = "Không xác định được"

EXAMPLES = [
    dict(q="Trong vườn bách thú có 15 con lạc đà có 1 bướu và một số con lạc đà có 2 bướu. Biết rằng chúng có tất cả 23 cái bướu. "
           "Hỏi chúng có tất cả bao nhiêu cái đầu?",
         opts=["8", "15", "17", "19", "23"], ans="D",
         sol=["15 con lạc đà 1 bướu có tất cả 15 cái bướu.",
              "Những con lạc đà 2 bướu có tổng số bướu là: 23 − 15 = 8 (cái).",
              "Vườn bách thú có số lạc đà 2 bướu là: 8 : 2 = 4 (con).",
              "Vườn bách thú có số lạc đà là: 15 + 4 = 19 (con). Như vậy, chúng có tất cả 19 cái đầu."]),
    dict(q="Ann, Bin, Joly và Lio cùng chơi trò chơi. Trong lượt chơi cuối cùng, Ann được 4 điểm, Bin 2, Joly 6 và Lio 5, như vậy 4 bạn "
           "đã kết thúc trò chơi với số điểm bằng nhau. Hỏi trước lượt chơi cuối cùng, thứ tự theo số điểm của các bạn như thế nào? "
           "Liệt kê theo thứ tự bắt đầu từ bạn có nhiều điểm nhất.",
         opts=["Ann, Bin, Joly, Lio", "Bin, Joly, Lio, Ann", "Joly, Lio, Ann, Bin", "Joly, Ann, Lio, Bin", "Bin, Ann, Lio, Joly"], cols=3, ans="E",
         sol=["Trước lượt chơi cuối cùng, số điểm của Ann kém 4 điểm so với số điểm cuối cùng. Tương tự, số điểm của Bin, Joly và Lio "
              "lần lượt kém 2, 6 và 5 điểm so với số điểm cuối cùng.",
              "Vậy trước lượt chơi cuối cùng, Bin có nhiều điểm nhất, đứng thứ hai là Ann, tiếp theo là Lio và Joly."]),
    dict(q="Trên mặt bàn có 3 hình: tam giác, tròn và vuông. Trong đó có 1 hình màu xanh, 1 hình màu đỏ và 1 hình màu vàng. "
           "Biết hình tam giác ở ngay bên phải hình màu xanh. Hình màu xanh không phải hình ở giữa. Hình vuông ở ngay bên phải hình màu vàng. "
           "Hỏi hình tròn có màu gì?",
         opts=["Xanh", "Vàng", "Đỏ", "Trắng", UNKNOWN], cols=3, ans="A",
         sol=["Vì hình tam giác ở ngay bên phải hình màu xanh, mà hình màu xanh không phải hình ở giữa nên hình tam giác là hình ở giữa.",
              "Hình vuông ở ngay bên phải hình màu vàng nên hình tam giác có màu vàng, hình vuông ở bên phải, bên trái là hình tròn.",
              "Và hình tròn có màu xanh."]),
    dict(q="Ở thị trấn Kẹo Ngọt, các trường học có một kì nghỉ kéo dài 4 tháng. Biết tháng thứ hai của kì nghỉ có số ngày ít hơn "
           "tháng thứ nhất, tháng thứ ba và tháng thứ tư. Hỏi tháng thứ nhất của kì nghỉ có bao nhiêu ngày?",
         opts=["28", "29", "30", "31", UNKNOWN], cols=3, ans="D",
         sol=["Tháng thứ hai trong 4 tháng có số ngày ít hơn cả 3 tháng còn lại, vậy tháng đó chỉ có thể là tháng Hai hoặc tháng Sáu.",
              "Vậy tháng thứ nhất của kì nghỉ là tháng Một hoặc tháng Năm, có 31 ngày."]),
    dict(q="Mi có 10 khối vuông: 4 khối màu đỏ, 3 khối màu xanh, 2 khối màu vàng và 1 khối màu nâu. Mi đã xếp 10 khối vuông đó thành "
           "một tháp hình (như hình vẽ) mà hai khối cùng màu không được xếp kề nhau. Hỏi khối vuông được đánh dấu trong hình có màu gì?",
         fig=img("vd5-de-bai", 34), opts=["đỏ", "xanh", "vàng", "nâu", UNKNOWN], cols=3, ans="A",
         sol=["Vì có 4 khối màu đỏ, mà hai khối cùng màu không được xếp kề nhau nên chỉ có 1 cách duy nhất để xếp 4 khối đó là: "
              "hàng trên cùng, hai vị trí ngoài cùng ở hàng dưới cùng và vị trí của khối vuông được đánh dấu trong hình (các khối Đ)."],
         sol_fig=img("vd5-loi-giai", 36)),
]

EXERCISES = [
    dict(q="Trong vườn bách thú khác có 10 con lạc đà. Mỗi con lạc đà có 1 hoặc 2 bướu. Biết chúng có tất cả 14 cái bướu. "
           "Hỏi trong vườn bách thú có bao nhiêu con lạc đà 2 bướu?", opts=["1", "2", "3", "4", "5"]),
    dict(q="Violet có 9 số: 1, 2, 3, 4, 5, 6, 7, 8 và 9. Bạn ấy đã lấy 2 cộng với một vài số và lấy 3 cộng với tất cả những số còn lại. "
           "Hỏi hiệu nhỏ nhất giữa hai kết quả mà Violet nhận được là bao nhiêu?", opts=["0", "1", "2", "3", "4"]),
    dict(q="Số chú lùn có thể trú mưa bên dưới mỗi cây nấm đúng bằng số đốm trên mỗi cây nấm đó. Hình bên dưới cho thấy một mặt của "
           "các cây nấm. Biết số đốm nhìn thấy từ mặt còn lại cũng giống như vậy. Hỏi nếu có 30 chú lùn đang tìm chỗ trú mưa, thì có "
           "bao nhiêu chú có thể bị ướt mưa (do không đủ chỗ trú mưa)?", fig=img("bt03-nam", 110), opts=["1", "2", "3", "4", "5"]),
    dict(q="Trong cơn mưa kẹo ngọt, Nam hứng được 15 viên kẹo dâu, 8 viên kẹo dừa và 7 viên kẹo nho. Việt hứng được 6 viên kẹo dâu, "
           "7 viên kẹo dừa và 9 viên kẹo nho. Hỏi Nam hứng được nhiều hơn Việt bao nhiêu viên kẹo?", opts=["6", "7", "8", "9", "10"]),
    dict(q="Một con kangaroo nhảy 10 bước trong 1 phút rồi nghỉ 3 phút, sau đó nó lại nhảy 10 bước trong 1 phút rồi nghỉ 3 phút và cứ "
           "như vậy. Hỏi sau ít nhất bao nhiêu phút, kangaroo có thể nhảy được 47 bước?", opts=["4", "5", "16", "17", "20"]),
    dict(q="Một con kangaroo đến hồ nước để uống nước. Trên đường đi từ ghế đá đến hồ nước, con kangaroo đã nhảy 7 bước, mỗi bước dài 6 m. "
           "Trên đường từ hồ nước quay lại ghế đá, kangaroo nhảy 4 bước dài 3 m và một số bước dài 2 m. Hỏi kangaroo đã nhảy bao nhiêu "
           "bước dài 2 m?", opts=["21", "16", "15", "14", "7"]),
    dict(q="Khi Pinocchio nói dối, mũi của bạn ấy dài thêm 6 cm. Còn khi bạn ấy nói thật, mũi bạn ấy ngắn lại 2 cm. Khi mũi của Pinocchio "
           "dài 9 cm, cậu ấy nói thật 1 lần và nói dối 1 lần. Hỏi sau đó, mũi của Pinocchio dài bao nhiêu xăng-ti-mét?",
         opts=["4 cm", "5 cm", "9 cm", "13 cm", "17 cm"]),
    dict(q="Ben đã chọn 1 hình vuông gồm 4 ô trong bảng mà tổng các số trong hình vuông đó lớn hơn 63. "
           "Hỏi số nào chắc chắn có trong hình vuông của Ben?",
         fig=svg_grid(4, 5, {(r, c): str(r * 5 + c + 1) for r in range(4) for c in range(5)}), opts=["14", "15", "17", "18", "20"]),
    dict(q="Một tên cướp biển có 2 cái hòm. Hòm bên trái có 10 đồng vàng, còn hòm bên phải là hòm rỗng. Từ ngày mai, mỗi ngày tên cướp "
           "biển đó sẽ cho thêm 1 đồng vàng vào hòm bên trái và 2 đồng vàng vào hòm bên phải. Hỏi sau bao nhiêu ngày thì số đồng vàng "
           "trong 2 hòm là bằng nhau?", opts=["5", "8", "10", "12", "Không bao giờ"], cols=3),
    dict(q="Mỗi tối Ben đều đưa ra dự đoán về thời tiết của ngày hôm sau: trời nắng hay trời mưa. Nếu đoán đúng, Ben sẽ được thưởng "
           "3 đồng vàng. Nếu sai, bạn ấy sẽ bị thu lại 2 đồng vàng. Trong 5 ngày vừa qua, Ben không có thêm mà cũng không mất đi đồng "
           "vàng nào. Hỏi trong thời gian đó, Ben có mấy dự đoán đúng?", opts=["1", "2", "3", "4", "5"]),
    dict(q="Mai mua một số cái bánh. Bạn ấy trả bốn đồng 2 euro và nhận lại một đồng 50 xu. Biết mỗi cái bánh có giá 1 euro và 50 xu. "
           "Hỏi Mai đã mua bao nhiêu cái bánh?", opts=["4", "5", "6", "15", "16"]),
    dict(q="Tom muốn mua một quả bóng nhưng bị thiếu 8 đô-la. Sam cũng muốn mua quả bóng đó nhưng bị thiếu 2 đô-la. Họ quyết định góp "
           "số tiền mình có để cùng mua quả bóng đó nhưng vẫn không đủ. Hỏi quả bóng đó có giá bao nhiêu đô-la?",
         opts=["13", "12", "11", "10", "9"]),
    dict(q="Thỏ có hai giỏ cà rốt: giỏ to và giỏ nhỏ. Thỏ lấy 3 củ cà rốt từ giỏ nhỏ và lấy thêm 2 củ cà rốt từ giỏ to. Khi đó, số củ "
           "cà rốt trong giỏ to nhiều hơn số củ cà rốt trong giỏ nhỏ là 5 củ. Hỏi ban đầu giỏ to có nhiều hơn giỏ nhỏ bao nhiêu củ cà rốt?",
         opts=["1", "2", "3", "4", "5"]),
    dict(q="Ann, Bin và Joly có tất cả 30 cái kẹo. Ann có ít kẹo hơn Bin và Bin có ít kẹo hơn Joly. Nếu Joly cho Ann 2 cái kẹo thì Joly "
           "có ít kẹo hơn Bin và Bin có ít kẹo hơn Ann. Hỏi Bin có bao nhiêu cái kẹo?", opts=["8", "9", "10", "11", "12"]),
    dict(q="Peter điền các số 1, 2, 3 và 4 vào các ô vuông trong hình bên dưới (mỗi ô điền một số). Bạn ấy đã điền trước số 1. Biết hai "
           "số trong hai ô kề (chung cạnh) với ô số 3 có tổng bằng 5. Hỏi số nào được điền vào ô có dấu “?”?",
         fig=svg_grid(2, 2, {(0, 0): "1", (1, 1): "?"}, cell=44), opts=["1", "2", "3", "4", UNKNOWN], cols=3),
    dict(q="John nhìn thấy 5 con kangaroo trưởng thành và 5 con kangaroo con. Trong đó có một số con kangaroo con đang ở trong túi của mẹ. "
           "John chỉ thấy được đầu và 2 chân trước của chúng. Những con kangaroo con còn lại đang chạy xung quanh bố mẹ chúng. John thấy "
           "được tất cả 7 cái đuôi. Hỏi John thấy được tất cả bao nhiêu cái chân?", opts=["40", "34", "28", "20", "17"]),
    dict(q="Bà Thỏ nói: “Tôi rất hạnh phúc.” Ông Cáo nói tiếp: “Bạn hạnh phúc gấp đôi tôi.” Ông Thỏ nói với ông Sóc: “Ông Cáo hạnh phúc "
           "gấp 6 lần ông.” Biết bà Thỏ hạnh phúc gấp 4 lần ông Thỏ. Hỏi ông Thỏ hạnh phúc hơn ông Sóc mấy lần?",
         opts=["2", "3", "4", "6", "12"]),
    dict(q="1 que kem có giá 1 đô-la, nhưng 6 que kem chỉ có giá 5 đô-la. Hỏi với 36 đô-la Ben có thể mua được nhiều nhất bao nhiêu que kem?",
         opts=["36", "30", "42", "43", "45"]),
    dict(q="Ba con chim bắt được tất cả bao nhiêu con ếch? Peli: “Tớ bắt được ít nhất 2 con ếch.” Holi: “Tớ bắt được nhiều ếch hơn Peli "
           "nhưng ít hơn Kanu.” Kanu: “Tớ không bắt được nhiều hơn 4 con ếch.”", fig=img("bt19-chim", 105), opts=["1", "2", "4", "9", "12"]),
    dict(q="Ann, Bin và Joly là anh chị em. Trong số họ có một cảnh sát, một luật sư và một kĩ sư. Biết: Ann lớn tuổi hơn cảnh sát, Bin "
           "không cùng tuổi với luật sư và luật sư ít tuổi hơn Joly. Trong số các câu bên dưới, câu nào đúng?",
         opts=["Joly là cảnh sát", "Bin là kĩ sư", "Ann không phải luật sư", "Joly là kĩ sư", "Không có câu nào đúng"], cols=3),
    dict(q="Số học sinh trong một lớp học nằm trong khoảng 17 đến 26 học sinh. Số học sinh nam bằng hai lần số học sinh nữ. Hỏi tổng các "
           "chữ số của số học sinh trong lớp là bao nhiêu?", opts=["4", "5", "6", "7", "8"]),
    dict(q="Tại trạm dừng đầu tiên, có 6 người lên một chiếc xe buýt. Tại hai trạm dừng tiếp theo, luôn có một nửa số hành khách xuống xe "
           "ở mỗi trạm và số người lên xe ở trạm sau luôn nhiều hơn số người lên xe ở trạm trước 1 người. Hỏi khi đến trạm dừng thứ tư, "
           "trên xe có bao nhiêu hành khách?", opts=["10", "11", "12", "13", "14"]),
    dict(q="Mỗi đội bóng của trường Kola có 4 bạn nam và 4 bạn nữ. Có 19 bạn nam và 22 bạn nữ đã đăng kí tham gia các đội bóng của trường. "
           "Hỏi nhà trường cần tuyển thêm bao nhiêu bạn nam và bao nhiêu bạn nữ để đủ thành viên cho 6 đội bóng?",
         opts=["1 bạn nam và 2 bạn nữ", "3 bạn nam và 2 bạn nữ", "5 bạn nam và 2 bạn nữ", "3 bạn nam và 0 bạn nữ",
               "Số thành viên hiện có đã đủ để chia thành 6 đội bóng"], cols=1),
    dict(q="Có 11 bông hoa trên một cây hoa hồng. Có một số con bướm và chuồn chuồn đến đậu trên những bông hoa (không có bông hoa nào có "
           "nhiều hơn 1 con côn trùng). Hơn một nửa số bông hoa không có con nào đậu, số con bướm gấp 2 lần số con chuồn chuồn. Hỏi có tất "
           "cả bao nhiêu con bướm và chuồn chuồn đậu trên những bông hoa đó?", opts=["1", "2", "3", "4", "5"]),
    dict(q="Tổng số tuổi của Tom và John là 23, tổng số tuổi của John và Alex là 24, tổng số tuổi của Tom và Alex là 25. "
           "Vậy số tuổi của người lớn tuổi nhất là:", opts=["10", "11", "12", "13", "14"]),
    dict(q="Ben gập một tờ giấy làm đôi, rồi tiếp tục gập thêm một lần nữa và cắt theo một đường thẳng (như hình vẽ). "
           "Hỏi sau khi cắt, Ben nhận được mấy mảnh giấy?", fig=img("bt26-gap-giay", 105), opts=["2", "3", "4", "5", "6"]),
    dict(q="Lio gập một tờ giấy hình vuông theo các bước rồi cắt như trong hình bên dưới. Hỏi tờ giấy sau khi cắt có dạng như thế nào?",
         fig=img("bt27-gap-giay", 95), opts=None, after_fig=img("bt27-dap-an", 165)),
    dict(q="Những tấm thẻ ở hàng trên đã được xếp theo thứ tự: K A N G A R O O, còn những tấm thẻ ở hàng bên dưới được xếp theo thứ tự: "
           "N R O A O K A G. Những tấm thẻ ở khác hàng, nhưng giống nhau sẽ được nối với nhau bằng 1 đoạn thẳng. Hỏi ta có thể kẻ được "
           "nhiều nhất bao nhiêu đoạn thẳng không cắt nhau?", fig=svg_cards("KANGAROO", "NROAOKAG"), opts=["1", "2", "3", "4", "5"]),
    dict(q="4 bạn cùng thi chạy: Ann, Bin, Coe và Den. Ann về đích đầu tiên hoặc thứ hai. Den về đích ở một trong hai vị trí cuối. Coe và "
           "Den không về đích cuối cùng. Coe về đích thứ hai hoặc thứ ba. Vậy kết quả kể từ người về đích cuối cùng là:",
         opts=["Bin, Coe, Den, Ann", "Ann, Bin, Coe, Den", "Bin, Ann, Coe, Den", "Ann, Den, Bin, Coe", "Bin, Den, Coe, Ann"], cols=3),
    dict(q="Một hình chữ nhật được chia thành 4 hình vuông nhỏ (như hình vẽ). Chu vi của hình vuông xám là 36 cm. "
           "Tính chu vi của hình chữ nhật.", fig=svg_rect30(), opts=["15 cm", "24 cm", "32 cm", "48 cm", "54 cm"]),
    dict(q="Một chiếc máy bay ở độ cao 1200 m bắt đầu hạ cánh xuống mặt đất. Cứ 10 giây, máy bay đó lại xuống được 80 m. "
           "Hỏi sau bao lâu thì máy bay hạ cánh xuống mặt đất?",
         opts=["1 phút", "1 phút 30 giây", "2 phút", "2 phút 30 giây", "3 phút"], cols=3),
]

ANSWERS = "DBACDCDACBBEDCDBBDDDCDCCDBADEDD"

SOLUTIONS = [
    ["Nếu tất cả đều là lạc đà 1 bướu thì sẽ thừa ra 4 cái bướu, đó là số bướu của những con lạc đà 2 bướu (mới được đếm 1 bướu).",
     "Vậy trong vườn bách thú đó có 4 con lạc đà 2 bướu."],
    ["Mỗi số từ 1 đến 9 được cộng đúng một lần, nên tổng hai kết quả luôn bằng 1 + 2 + … + 9 = 45.",
     "45 là số lẻ nên hai kết quả không thể bằng nhau: hiệu nhỏ nhất ít nhất là 1.",
     "Ví dụ: 2 + 4 + 7 + 9 = 22 và 3 + 1 + 5 + 6 + 8 = 23, hiệu bằng 1. (Lời giải được trình bày lại.)"],
    ["Số đốm trên các cây nấm tính từ bên trái lần lượt là: cây thứ nhất 3 + 3 + 1 = 7; cây thứ hai 3 + 3 = 6; "
     "cây thứ ba 5 + 5 = 10; cây thứ tư 2 + 2 + 1 + 1 = 6 (đốm).",
     "Bốn cây nấm có tất cả 7 + 6 + 10 + 6 = 29 (đốm). Mà có 30 chú lùn, vậy sẽ có 1 chú lùn bị ướt mưa."],
    ["Nam hứng được: 15 + 8 + 7 = 30 (viên kẹo). Việt hứng được: 6 + 7 + 9 = 22 (viên kẹo).",
     "Như vậy Nam hứng được nhiều hơn Việt: 30 − 22 = 8 (viên kẹo)."],
    ["Để nhảy được 47 bước, kangaroo cần nhảy ít nhất 5 lần 10 bước, tức là cần ít nhất 5 phút.",
     "Giữa hai lần nhảy liên tiếp, nó cần nghỉ 3 phút, tức là nó cần 4 lần nghỉ, hay nghỉ tất cả: 3 × 4 = 12 (phút).",
     "Vậy để nhảy được 47 bước, kangaroo cần ít nhất: 5 + 12 = 17 (phút)."],
    ["Độ dài quãng đường từ hồ nước đến ghế đá là: 6 × 7 = 42 (m).",
     "Sau 4 bước nhảy dài 3 m thì kangaroo cần nhảy quãng đường dài là: 42 − 3 × 4 = 30 (m).",
     "Vậy kangaroo thực hiện số bước nhảy dài 2 m là: 30 : 2 = 15 (bước)."],
    ["Ban đầu, mũi của Pinocchio dài 9 cm. Sau 1 lần nói thật và 1 lần nói dối, mũi của bạn ấy dài: 9 − 2 + 6 = 13 (cm)."],
    ["Nếu hình vuông Ben chọn nằm trên hai hàng đầu tiên thì tổng của 4 ô lớn nhất có thể là 4 + 5 + 9 + 10 = 28 < 63.",
     "Nếu hình vuông nằm trên hai hàng ở giữa bảng thì tổng của 4 ô lớn nhất có thể là 9 + 10 + 14 + 15 = 48 < 63.",
     "Vậy hình vuông Ben chọn chắc chắn nằm trên hai hàng dưới cùng. Hình vuông có tổng lớn nhất: 14 + 15 + 19 + 20 = 68; "
     "lớn thứ hai: 13 + 14 + 18 + 19 = 64 (hình tiếp theo chỉ có 12 + 13 + 17 + 18 = 60).",
     "Như vậy trong các số kể trên, số chắc chắn có trong hình vuông của Ben là 14."],
    ["Học sinh có thể liệt kê số đồng vàng trong 2 chiếc hòm sau mỗi ngày và so sánh. Hoặc nhận xét: mỗi ngày hiệu số đồng vàng giữa "
     "2 cái hòm giảm bớt 1.",
     "Mà ban đầu hiệu số bằng 10, vậy sau 10 ngày số đồng vàng trong 2 hòm là bằng nhau."],
    ["Ben chắc chắn phải có nhiều hơn 1 dự đoán đúng: nếu chỉ có 1 dự đoán đúng thì Ben nhận được 3 đồng vàng nhưng lại bị thu "
     "2 × 4 = 8 (đồng vàng).",
     "Với 2 dự đoán đúng, Ben nhận được 3 × 2 = 6 (đồng vàng) và với 3 dự đoán sai, Ben bị thu 2 × 3 = 6 (đồng vàng).",
     "Như vậy, trong thời gian đó Ben có 2 dự đoán đúng."],
    ["4 đồng 2 euro = 8 euro = 800 xu. Giá mỗi cái bánh là: 100 + 50 = 150 (xu).",
     "Số tiền Mai dùng để mua bánh là: 800 − 50 = 750 (xu).",
     "Nếu Mai mua 4 cái bánh thì cần trả 150 + 150 + 150 + 150 = 600 (xu); nếu mua 5 cái bánh thì cần trả 600 + 150 = 750 (xu). "
     "Vậy Mai đã mua 5 cái bánh."],
    ["Nếu số tiền của mỗi người nhiều hơn (hoặc bằng) số tiền mà người còn lại đang thiếu thì góp lại chắc chắn đủ mua quả bóng.",
     "Như vậy, số tiền của mỗi người chắc chắn ít hơn số tiền mà người còn lại bị thiếu: Tom có ít hơn 2 đô-la, tức là Tom có 1 đô-la.",
     "Vậy quả bóng có giá 8 + 1 = 9 (đô-la). (Nếu quả bóng có giá lớn hơn 9 đô-la thì họ chắc chắn góp đủ tiền mua bóng.)"],
    ["Số cà rốt lấy ra từ giỏ nhỏ nhiều hơn số cà rốt lấy ra từ giỏ to là 1 củ. Mà ban đầu giỏ to nhiều cà rốt hơn giỏ nhỏ, "
     "vậy hiệu số cà rốt giữa hai giỏ tăng thêm 1.",
     "Vậy ban đầu giỏ to có nhiều hơn giỏ nhỏ: 5 − 1 = 4 (củ cà rốt)."],
    ["Sau khi Joly cho Ann 2 cái kẹo thì Joly có ít kẹo nhất, Ann có nhiều kẹo nhất và Bin vẫn “ở giữa”.",
     "Tức là số kẹo mà 3 bạn có lúc đầu là 3 số liên tiếp (hơn kém nhau 1). Ta có: 9 + 10 + 11 = 30. Vậy Bin có 10 cái kẹo."],
    ["Hai số trong hai ô kề với ô số 3 có tổng bằng 5, đó là số 1 và số 4.",
     "Mà số 3 ở cạnh số 1, tức là ở một trong hai ô trống còn lại của bảng; khi đó ô có dấu “?” kề với ô số 3.",
     "Vậy số 4 được điền vào ô có dấu “?”."],
    ["Trong số 7 cái đuôi mà John nhìn thấy có 5 đuôi của kangaroo trưởng thành và 2 đuôi của kangaroo con. "
     "Như vậy có 3 con kangaroo đang ở trong túi của mẹ.",
     "Số chân kangaroo trưởng thành mà John thấy là: 4 × 5 = 20 (cái). Số chân kangaroo con mà John thấy là: 4 × 2 + 2 × 3 = 14 (cái).",
     "Vậy John thấy tất cả số chân là: 20 + 14 = 34 (cái)."],
    ["Bà Thỏ hạnh phúc gấp 4 lần ông Thỏ, bà Thỏ lại hạnh phúc gấp đôi ông Cáo. Như vậy ông Cáo hạnh phúc gấp 2 lần ông Thỏ.",
     "Ông Cáo lại hạnh phúc gấp 6 lần ông Sóc. Như vậy ông Thỏ hạnh phúc gấp 3 lần ông Sóc."],
    ["Ta có 5 × 7 = 35, vậy Ben có thể dùng 5 đô-la để mua 6 que kem trong 7 lần và dùng 1 đô-la còn lại để mua 1 que kem.",
     "Như vậy, Ben có thể mua được nhiều nhất: 6 × 7 + 1 = 43 (que kem)."],
    ["Dựa vào câu nói của Holi, ta biết được Peli bắt được ít ếch nhất và Kanu bắt được nhiều ếch nhất.",
     "Số ếch mà Peli bắt được có thể là 2, 3, 4, … con (ít nhất là 2 con). Số ếch mà Kanu bắt được có thể là 0, 1, 2, 3, 4 con "
     "(không nhiều hơn 4 con).",
     "Mà Holi bắt được nhiều ếch hơn Peli nhưng ít hơn Kanu, vậy Peli bắt được 2 con ếch, Kanu bắt được 4 con ếch và Holi bắt được 3 con ếch.",
     "Ba con chim bắt được tất cả: 2 + 3 + 4 = 9 (con ếch)."],
    ["Vì Bin không cùng tuổi với luật sư và luật sư ít tuổi hơn Joly nên Bin và Joly không phải luật sư. Như vậy Ann là luật sư.",
     "Mà Ann lớn tuổi hơn cảnh sát nên Bin là cảnh sát (vì Ann ít tuổi hơn Joly), còn Joly là kĩ sư. Như vậy, câu D đúng."],
    ["Số học sinh nam bằng hai lần số học sinh nữ, vậy tổng số học sinh cả lớp bằng ba lần số học sinh nữ.",
     "Trong các số từ 17 đến 26 có những số 18, 21, 24 có thể là số học sinh cả lớp (vì chia hết cho 3).",
     "Vậy tổng các chữ số của số học sinh trong lớp có thể là 9, 3 hoặc 6; trong các đáp án chỉ có 6."],
    ["Khi đến trạm dừng thứ hai, trên xe có 6 hành khách. Tại đó có 6 : 2 = 3 hành khách xuống xe và 3 hành khách ở lại; "
     "số người lên xe là 6 + 1 = 7. Sau trạm dừng thứ hai, trên xe có 3 + 7 = 10 (hành khách).",
     "Khi đến trạm dừng thứ ba, trên xe có 10 hành khách. Tại đó có 5 hành khách xuống xe và 5 hành khách ở lại; số người lên xe là 7 + 1 = 8.",
     "Vậy khi đến trạm dừng thứ tư, trên xe có: 5 + 8 = 13 (hành khách)."],
    ["Để đủ 6 đội bóng thì nhà trường cần tất cả 24 bạn nam và 24 bạn nữ (vì 4 × 6 = 24).",
     "Vậy nhà trường cần tuyển thêm: 24 − 19 = 5 (bạn nam) và 24 − 22 = 2 (bạn nữ)."],
    ["Mỗi bông hoa chỉ có 0 hoặc 1 con côn trùng đậu trên đó. Số con bướm nhiều gấp 2 lần số con chuồn chuồn, vậy số bông hoa có côn "
     "trùng đậu có thể là 3, 6 hoặc 9 bông (vì 2 + 1 = 3, 4 + 2 = 6, 6 + 3 = 9).",
     "Mà hơn một nửa số bông hoa không có con nào đậu, nên số bông hoa có côn trùng đậu chỉ có thể là 3 bông.",
     "Hay có tất cả 3 con bướm và chuồn chuồn đậu trên những bông hoa đó."],
    ["Nếu ta lấy 23 cộng với 24 và cộng với 25 thì kết quả nhận được đúng bằng hai lần tổng số tuổi của Tom, John và Alex "
     "(vì trong tổng đó, số tuổi của mỗi người được cộng hai lần).",
     "Vậy tổng số tuổi của Tom, John và Alex là: (23 + 24 + 25) : 2 = 36 (tuổi).",
     "Tổng số tuổi của hai người ít tuổi nhất chính là tổng số tuổi của Tom và John. Vậy người lớn tuổi nhất có: 36 − 23 = 13 (tuổi)."],
    ["Sau khi cắt, nửa bên trên (của hình cuối cùng trên đề bài) không rời nhau, tạo thành 1 hình chữ nhật lớn.",
     "Còn nửa bên dưới sẽ tạo thành 2 hình chữ nhật nhỏ hơn. Vậy Ben nhận được 3 mảnh giấy."],
    ["Tờ giấy được gập 4 lần và hình nhận được có 8 đỉnh."],
    ["Ta tìm các nhóm thẻ được xếp theo thứ tự đúng ở hàng dưới. Số tấm thẻ được sắp xếp theo thứ tự đúng của một nhóm chính là số "
     "đoạn thẳng không cắt nhau mà ta có thể tạo được.",
     "Những nhóm thẻ có thể kể ra là: N-R-O-O, R-O-O, O-O, K-A-G, … Không có nhóm 5 tấm thẻ nào được sắp xếp theo thứ tự đúng.",
     "Vậy ta có thể kẻ được nhiều nhất 4 đoạn thẳng không cắt nhau."],
    ["Den về đích ở một trong hai vị trí cuối cùng nhưng Den lại không về đích cuối cùng. Vậy Den về đích thứ ba và người về đích cuối "
     "cùng là Bin.",
     "Suy ra Coe về đích ở vị trí thứ hai và Ann về đích đầu tiên. Kể từ người về cuối: Bin, Den, Coe, Ann."],
    ["Độ dài cạnh của hình vuông màu xám là: 36 : 4 = 9 (cm).",
     "Cạnh hình vuông nhỏ nhất bằng một nửa cạnh hình vuông lớn thứ hai, nên cột bên phải cao bằng 3 cạnh nhỏ: cạnh nhỏ nhất là "
     "9 : 3 = 3 (cm).",
     "Vậy chu vi của hình chữ nhật là: 9 + 3 + 3 + 9 + 3 + 3 + 9 + 9 = 48 (cm)."],
    ["Máy bay cần hạ 1200 : 80 = 15 lần, mỗi lần 10 giây, tức là 150 giây.",
     "Sau 150 giây, tức là sau 2 phút 30 giây, máy bay hạ cánh xuống mặt đất."],
]


def options_html(opts, cols=5):
    if not opts:
        return ""
    cells = "".join(f'<span><b>{LETTERS[i]}.</b> {html.escape(o)}</span>' for i, o in enumerate(opts))
    return f'<div class="opts cols{cols}">{cells}</div>'


def problem_html(label, item, solution=None, answer=None, sol_fig=None):
    parts = [f'<div class="problem"><p><b class="label">{label}.</b> {html.escape(item["q"])}</p>']
    if item.get("fig"):
        parts.append(f'<div class="fig">{item["fig"]}</div>')
    if item.get("after_fig"):
        parts.append(f'<div class="fig">{item["after_fig"]}</div>')
    parts.append(options_html(item.get("opts"), item.get("cols", 5)))
    if solution:
        parts.append('<div class="guide"><b>Hướng dẫn.</b> ' + " ".join(html.escape(s) for s in solution) + "</div>")
        if sol_fig:
            parts.append(f'<div class="fig">{sol_fig}</div>')
        parts.append(f'<p class="choose">Chọn đáp án ({answer}).</p>')
    parts.append("</div>")
    return "".join(parts)


def build_html():
    if len(EXERCISES) != len(ANSWERS) or len(SOLUTIONS) != len(ANSWERS):
        raise SystemExit("exercise/answer/solution counts differ")
    body = [
        '<header><div class="kicker">Tài liệu ôn tập · IKMC Lớp 1–2</div>',
        "<h1>Chuyên đề 12. Một số bài toán nâng cao</h1>",
        f'<p class="source">Tổng hợp từ: {html.escape(SOURCE)}. Gồm 5 ví dụ minh họa có hướng dẫn, 31 bài tập, đáp án và hướng dẫn giải.</p></header>',
        "<h2>12.1. Ví dụ minh họa</h2>",
    ]
    for n, ex in enumerate(EXAMPLES, start=1):
        body.append(problem_html(f"Ví dụ {n}", ex, ex["sol"], ex["ans"], ex.get("sol_fig")))
    body.append("<h2>12.2. Bài tập</h2>")
    for n, ex in enumerate(EXERCISES, start=1):
        body.append(problem_html(f"Bài tập {n}", ex))
    body.append('<h2 class="break">12.3. Đáp án và hướng dẫn giải</h2><div class="key">')
    body.extend(f"<span>{n}. {a}</span>" for n, a in enumerate(ANSWERS, start=1))
    body.append("</div>")
    for n, (steps, ans) in enumerate(zip(SOLUTIONS, ANSWERS), start=1):
        body.append(f'<div class="problem"><p><b class="label">Bài tập {n}.</b> ' + " ".join(html.escape(s) for s in steps)
                    + f'</p><p class="choose">Chọn đáp án ({ans}).</p></div>')
    css = """
    @page { size: A4; margin: 15mm 16mm 16mm; }
    * { box-sizing: border-box; }
    body { font-family: 'Times New Roman', 'Segoe UI', serif; font-size: 12.2pt; line-height: 1.42; color: #111; }
    header { border-bottom: 2px solid #111; margin-bottom: 4mm; padding-bottom: 2mm; }
    .kicker { font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.5pt; letter-spacing: .04em; text-transform: uppercase; color: #555; }
    h1 { font-family: 'Segoe UI', Arial, sans-serif; font-size: 20pt; margin: 1mm 0 1mm; }
    h2 { font-family: 'Segoe UI', Arial, sans-serif; font-size: 14pt; margin: 5mm 0 2mm; }
    h2.break { break-before: page; }
    .source { font-size: 10pt; color: #444; margin: 0; }
    .problem { break-inside: avoid; margin: 0 0 3.2mm; }
    .problem p { margin: 0 0 1.2mm; text-align: justify; }
    .label { font-weight: 700; }
    .fig { text-align: center; margin: 1.5mm 0; }
    .opts { display: grid; gap: 1mm 4mm; margin: 0 0 0 4mm; }
    .opts.cols5 { grid-template-columns: repeat(5, 1fr); }
    .opts.cols3 { grid-template-columns: repeat(3, 1fr); }
    .opts.cols1 { grid-template-columns: 1fr; }
    .guide { margin: 1mm 0 0; text-align: justify; }
    .choose { margin: 0.5mm 0 0; }
    .key { display: grid; grid-template-columns: repeat(8, 1fr); gap: 1.5mm; margin: 2mm 0 4mm; }
    .key span { border: 1px solid #111; padding: .6mm 2mm; font-weight: 700; }
    """
    return f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{html.escape(TITLE)}</title><style>{css}</style></head><body>{"".join(body)}</body></html>'


def print_pdf(html_text, out_pdf):
    browser = next((b for b in BROWSERS if b.exists()), None) or shutil.which("chrome") or shutil.which("msedge")
    if not browser:
        raise SystemExit("Chrome/Edge not found")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "doc.html"
        src.write_text(html_text, encoding="utf-8")
        subprocess.run([str(browser), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={Path(tmp) / 'profile'}", f"--print-to-pdf={out_pdf}", src.as_uri()],
                       check=True, timeout=120, capture_output=True)
    if not out_pdf.exists():
        raise SystemExit("PDF was not produced")


def main():
    pdf_path = EXAMS / f"{DOC_ID}.pdf"
    cover_path = EXAMS / f"{DOC_ID}-cover.webp"
    print_pdf(build_html(), pdf_path)

    doc = fitz.open(pdf_path)
    pages = [{"page": i + 1, "text": page.get_text().strip(), "method": "embedded"} for i, page in enumerate(doc)]
    pix = doc[0].get_pixmap(dpi=60)
    cover = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    cover.thumbnail((360, 520))
    cover.save(cover_path, "WEBP", quality=80)
    page_count = doc.page_count
    doc.close()

    index = json.loads(INDEX.read_text(encoding="utf-8"))
    entry = {
        "id": DOC_ID, "title": TITLE, "year": None, "questionCount": len(EXAMPLES) + len(EXERCISES),
        "pageCount": page_count, "language": "Tiếng Việt", "kind": "practice",
        "pdfUrl": f"/exams/{DOC_ID}.pdf", "coverUrl": f"/exams/{DOC_ID}-cover.webp", "pages": pages,
    }
    docs = [d for d in index["documents"] if d["id"] != DOC_ID] + [entry]
    index.update({
        "generatedAt": dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(timespec="seconds"),
        "documentCount": len(docs),
        "questionCount": sum(d["questionCount"] for d in docs),
        "pageCount": sum(d["pageCount"] for d in docs),
        "documents": docs,
    })
    INDEX.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{pdf_path.name}: {page_count} pages, {pdf_path.stat().st_size // 1024} KB; library now "
          f"{index['documentCount']} documents, {index['questionCount']} questions, {index['pageCount']} pages")


if __name__ == "__main__":
    main()

import os
import sys
import csv
import argparse
from pathlib import Path
from typing import List, Dict, Tuple

# ---- Dependencias externas ----
try:
    from PIL import Image, ImageOps
except Exception:
    print("❌ Falta Pillow. Instalá: pip install pillow")
    raise

try:
    from docx import Document
    from docx.shared import Inches, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
except Exception:
    print("❌ Falta python-docx. Instalá: pip install python-docx")
    raise

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    from reportlab.lib.units import cm
except Exception:
    print("❌ Falta reportlab. Instalá: pip install reportlab")
    raise

# -------------------------------------------------------
# Config
# -------------------------------------------------------
ALLOW_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")
IMG_BG_COLOR = "white"

# DOCX: ancho máx. (dos imágenes por página, una arriba y otra abajo)
DOCX_MAX_WIDTH_IN = 6.3  # ~16 cm, ajusta si querés más margen

# PDF: A4 y márgenes
A4_W, A4_H = A4
MARGIN_PT = 2 * cm

# -------------------------------------------------------
def find_classes(base_dir: Path):
    classes = []
    for p in sorted([x for x in base_dir.iterdir() if x.is_dir()]):
        # al menos una imagen directa o en subcarpetas
        any_img = False
        for root, _, files in os.walk(p):
            for f in files:
                if f.lower().endswith(ALLOW_EXTS):
                    any_img = True
                    break
            if any_img:
                break
        if any_img:
            classes.append(p)
    return classes

def collect_images_by_class(base_dir: Path) -> Dict[str, List[Path]]:
    data: Dict[str, List[Path]] = {}
    for cdir in find_classes(base_dir):
        imgs = []
        for root, _, files in os.walk(cdir):
            for f in files:
                if f.lower().endswith(ALLOW_EXTS):
                    imgs.append(Path(root) / f)
        imgs.sort()
        if imgs:
            data[cdir.name] = imgs
    return data

# -------------------------------------------------------
# Imagen utils
# -------------------------------------------------------
def open_as_rgb(path: Path) -> Image.Image:
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA"):
        bg = Image.new("RGB", im.size, IMG_BG_COLOR)
        bg.paste(im, mask=im.split()[-1])
        im = bg
    elif im.mode != "RGB":
        im = im.convert("RGB")
    return im

def fit_in_box(w: int, h: int, max_w: int, max_h: int) -> Tuple[int, int, float]:
    scale = min(max_w / w, max_h / h)
    return int(w * scale), int(h * scale), scale

# -------------------------------------------------------
# DOCX (2 imágenes por página)
# -------------------------------------------------------
def create_docx_2pp(pack: Dict[str, List[Path]], out_docx: Path, index_rows: List[Dict]):
    doc = Document()

    # Tamaño página ~A4 y márgenes estándar (en twips)
    section = doc.sections[0]
    section.page_width = 11906   # 21cm
    section.page_height = 16838  # 29.7cm
    for m in (section.top_margin, section.bottom_margin, section.left_margin, section.right_margin):
        m = 720  # ~1.27cm

    # Estilos
    style_title = doc.styles["Title"]
    style_title.font.name = "Calibri"
    style_title._element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')

    h1 = doc.styles["Heading 1"]
    h1.font.name = "Calibri"
    h1._element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
    h1.font.size = Pt(20)

    h2 = doc.styles["Heading 2"]
    h2.font.name = "Calibri"
    h2._element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
    h2.font.size = Pt(14)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
    normal.font.size = Pt(10)

    # Portada
    p = doc.add_paragraph()
    r = p.add_run("ECG – Paquete de impresión por clases (2 imágenes por página)")
    p.style = doc.styles["Title"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph("Generado automáticamente. Cada página contiene dos imágenes con su nombre de archivo como pie.")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

    page_num = 2  # portada = 1

    for cls, images in pack.items():
        # Portadilla de clase
        heading = doc.add_heading(cls, level=1)
        heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
        doc.add_paragraph(f"Total imágenes: {len(images)}")
        doc.add_page_break()
        page_num += 1

        # Paquetes de a dos
        i = 0
        while i < len(images):
            # Imagen 1
            img1 = images[i]
            doc.add_heading(img1.name, level=2)
            run1 = doc.add_paragraph().add_run()
            run1.add_picture(str(img1), width=Inches(DOCX_MAX_WIDTH_IN))
            cap1 = doc.add_paragraph(img1.name)
            cap1.alignment = WD_ALIGN_PARAGRAPH.CENTER

            slot_used = 1
            i += 1

            # Imagen 2 (si hay)
            if i < len(images):
                img2 = images[i]
                doc.add_heading(img2.name, level=2)
                run2 = doc.add_paragraph().add_run()
                run2.add_picture(str(img2), width=Inches(DOCX_MAX_WIDTH_IN))
                cap2 = doc.add_paragraph(img2.name)
                cap2.alignment = WD_ALIGN_PARAGRAPH.CENTER
                slot_used = 2
                i += 1

            # Cerrar página
            doc.add_page_break()

            # CSV index para la/las imágenes de esta página
            # Nota: Se registra la misma página para ambos slots
            # (slot=1 arriba, slot=2 abajo)
            # img1:
            index_rows.append({
                "target": "DOCX",
                "class": cls,
                "filename": img1.name,
                "abs_path": str(img1.resolve()),
                "page": page_num,
                "slot": 1
            })
            if slot_used == 2:
                index_rows.append({
                    "target": "DOCX",
                    "class": cls,
                    "filename": img2.name,
                    "abs_path": str(img2.resolve()),
                    "page": page_num,
                    "slot": 2
                })
            page_num += 1

    doc.save(out_docx)

# -------------------------------------------------------
# PDF (2 imágenes por página)
# -------------------------------------------------------
def create_pdf_2pp(pack: Dict[str, List[Path]], out_pdf: Path, index_rows: List[Dict]):
    c = canvas.Canvas(str(out_pdf), pagesize=A4)
    page_num = 1

    def footer():
        c.setFont("Helvetica", 9)
        c.drawCentredString(A4_W/2, 1.2*cm, f"{page_num}")

    # Portada
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(A4_W/2, A4_H - 4*cm, "ECG – Paquete de impresión por clases")
    c.setFont("Helvetica", 11)
    c.drawCentredString(A4_W/2, A4_H - 5*cm, "Dos imágenes por página con pie de nombre de archivo.")
    footer()
    c.showPage()
    page_num += 1

    # Cajas para dos imágenes (arriba y abajo)
    # Dejamos espacio para título con el filename
    top_title_h = 0.8 * cm
    bottom_title_h = 0.8 * cm

    # Alturas útiles por mitad
    half_h = (A4_H - 2*MARGIN_PT) / 2

    # Para cada clase
    for cls, images in pack.items():
        # Portadilla de clase
        c.setFont("Helvetica-Bold", 20)
        c.drawString(MARGIN_PT, A4_H - MARGIN_PT - 1*cm, cls)
        c.setFont("Helvetica", 11)
        c.drawString(MARGIN_PT, A4_H - MARGIN_PT - 2*cm, f"Total imágenes: {len(images)}")
        footer()
        c.showPage()
        page_num += 1

        i = 0
        while i < len(images):
            # Calculamos cajas de imagen
            # Zona superior
            top_y1 = A4_H - MARGIN_PT - top_title_h  # tope donde va el título superior
            top_y2 = A4_H/2 + MARGIN_PT              # base aprox. de la mitad superior
            top_img_max_h = (top_y1 - top_y2) - 0.5*cm  # deja espacio visual
            top_img_max_w = A4_W - 2*MARGIN_PT

            # Zona inferior
            bot_y1 = A4_H/2 - 0.5*cm
            bot_y2 = MARGIN_PT + bottom_title_h
            bot_img_max_h = (bot_y1 - bot_y2) - 0.5*cm
            bot_img_max_w = A4_W - 2*MARGIN_PT

            # Imagen superior
            img1 = images[i]
            try:
                im1 = open_as_rgb(img1)
                iw1, ih1 = im1.size
                new_w1, new_h1, _ = fit_in_box(iw1, ih1, int(top_img_max_w), int(top_img_max_h))
                x1 = (A4_W - new_w1) // 2
                y1 = int(top_y2 + (top_img_max_h - new_h1)/2)

                # Título/archivo arriba
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(A4_W/2, A4_H - MARGIN_PT - 0.5*cm, img1.name)

                c.drawImage(ImageReader(im1), x1, y1, width=new_w1, height=new_h1, preserveAspectRatio=True)

                # Pie
                c.setFont("Helvetica", 10)
                c.drawCentredString(A4_W/2, y1 - 0.3*cm, img1.name)

                index_rows.append({
                    "target": "PDF",
                    "class": cls,
                    "filename": img1.name,
                    "abs_path": str(img1.resolve()),
                    "page": page_num,
                    "slot": 1
                })

            except Exception as e:
                c.setFont("Helvetica-Bold", 12)
                c.drawString(MARGIN_PT, A4_H - MARGIN_PT - 1*cm, f"Error con {img1.name}: {e}")

            i += 1

            # Imagen inferior (si hay)
            if i < len(images):
                img2 = images[i]
                try:
                    im2 = open_as_rgb(img2)
                    iw2, ih2 = im2.size
                    new_w2, new_h2, _ = fit_in_box(iw2, ih2, int(bot_img_max_w), int(bot_img_max_h))
                    x2 = (A4_W - new_w2) // 2
                    y2 = int(bot_y2 + (bot_img_max_h - new_h2)/2)

                    # Título/archivo (debajo de la mitad)
                    c.setFont("Helvetica-Bold", 12)
                    c.drawCentredString(A4_W/2, A4_H/2 - 0.2*cm, img2.name)

                    c.drawImage(ImageReader(im2), x2, y2, width=new_w2, height=new_h2, preserveAspectRatio=True)

                    # Pie
                    c.setFont("Helvetica", 10)
                    c.drawCentredString(A4_W/2, y2 - 0.3*cm, img2.name)

                    index_rows.append({
                        "target": "PDF",
                        "class": cls,
                        "filename": img2.name,
                        "abs_path": str(img2.resolve()),
                        "page": page_num,
                        "slot": 2
                    })

                except Exception as e:
                    c.setFont("Helvetica-Bold", 12)
                    c.drawString(MARGIN_PT, A4_H - MARGIN_PT - 1*cm, f"Error con {img2.name}: {e}")

                i += 1

            # Cerrar página
            footer()
            c.showPage()
            page_num += 1

    c.save()

# -------------------------------------------------------
def write_index_csv(index_rows: List[Dict], out_csv: Path):
    fieldnames = ["target", "class", "filename", "abs_path", "page", "slot"]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in index_rows:
            w.writerow(r)

# -------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Genera DOCX y PDF con 2 imágenes por página (separadas por clase) + CSV índice.")
    parser.add_argument("--base", type=str, default=str(Path("dataset_real") / "source"), help="Carpeta base con subcarpetas por clase.")
    parser.add_argument("--out", type=str, default=str(Path("dataset_real") / "print_pack"), help="Carpeta de salida.")
    args = parser.parse_args()

    base_dir = Path(args.base).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if not base_dir.exists():
        print(f"❌ Carpeta base no encontrada: {base_dir}")
        sys.exit(1)

    pack = collect_images_by_class(base_dir)
    if not pack:
        print("❌ No se encontraron imágenes en subcarpetas de la base.")
        sys.exit(1)

    total_imgs = sum(len(v) for v in pack.values())
    print(f"✅ Clases: {len(pack)} | Imágenes totales: {total_imgs}")

    out_docx = out_dir / "print_pack_2pp.docx"
    out_pdf  = out_dir / "print_pack_2pp.pdf"
    out_csv  = out_dir / "print_pack_2pp_index.csv"

    index_rows: List[Dict] = []

    print("📝 Generando DOCX (2 por página)...")
    create_docx_2pp(pack, out_docx, index_rows)
    print(f"   → {out_docx}")

    print("📄 Generando PDF (2 por página)...")
    create_pdf_2pp(pack, out_pdf, index_rows)
    print(f"   → {out_pdf}")

    print("📑 Escribiendo índice CSV...")
    write_index_csv(index_rows, out_csv)
    print(f"   → {out_csv}")

    print("Listo. Podés imprimir el PDF o editar el DOCX.")

if __name__ == "__main__":
    main()


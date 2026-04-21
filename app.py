import streamlit as st
import re
import unicodedata
import io
import zipfile
from collections import defaultdict
from fpdf import FPDF

st.set_page_config(page_title="Dividir Planillas por Zona", layout="wide")
st.title("📄 Divisor de Planillas por Zona")
st.write("Sube un archivo de planillas para separar y generar PDFs por zona.")

def normalizar_zona(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ASCII", "ignore").decode()
    s = s.upper()
    s = s.replace("\u00A0", " ")
    s = re.sub(r"\s+", "", s)
    s = s.replace("-", "")
    s = s.replace(".", "")
    return s

MAPEO_ZONAS_NORM = {
    normalizar_zona("ZONA  A   C A P I T A L"): "Zona A",
    normalizar_zona("ZONA  B   C A P I T A L"): "Zona B",
    normalizar_zona("ZONA  C   C A P I T A L"): "Zona C",
    normalizar_zona("ZONA  D   C A P I T A L"): "Zona D",
    normalizar_zona("ZONA  E"): "Zona E",
    normalizar_zona("ZONA  F   C A U C E T E - 2 5  D E  M A Y O"): "Zona F",
    normalizar_zona("ZONA  G   J A C H A L"): "Zona G",
    normalizar_zona("ZONA  L   I G L E S I A ( VA.  IGLESIA )"): "Zona L",
    normalizar_zona("M   V A L L E    F E R T I L"): "Zona M",
    normalizar_zona("ZONA  O   R I V A D A V I A  - U L L U M - Z O N D A"): "Zona O",
    normalizar_zona("ZONA  P   STA. L U C I A - 9 DE J U L I O - SAN  M A R T I N"): "Zona P",
    normalizar_zona("ZONA  R   R A W - P O C - S A R"): "Zona R",
    normalizar_zona("ZONA  S   C H I - A L B - A N G"): "Zona S",
    normalizar_zona("T   C A L I N G A S T A ( BARREAL )"): "Zona T",
    normalizar_zona("ZONA  V   P R I V A D A"): "Zona V",
    normalizar_zona("ZONA  Y"): "Zona Y",
}

uploaded_file = st.file_uploader("Elige un archivo de planillas", type=None)

if uploaded_file is not None:
    try:
        stringio = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
        text_content = stringio.read()

        st.subheader("Vista previa del texto:")
        st.text_area("Contenido", text_content, height=200, key="preview")

        if st.button("Separar por Zonas y Generar PDFs", type="primary"):
            zonas = defaultdict(list)
            encabezado_general = []
            zona_actual = None
            capturando_encabezado = True
            Periodo = "Sueldos"

            for linea in text_content.split('\n'):
                linea = linea.replace('\x00', ' ')
                if "POR EL PROGRAMA TSGPLAEP" in linea.upper():
                    m = re.search(r"\((\d{4})\)", linea)
                    if m:
                        Periodo = m.group(1)

                texto_busqueda = "MINISTERIO DE EDUCACION                  "
                if texto_busqueda in linea:
                    capturando_encabezado = False
                    idx = linea.index(texto_busqueda) + len(texto_busqueda)
                    zona_info = linea[idx:idx+60].strip()
                    zona_actual = MAPEO_ZONAS_NORM.get(normalizar_zona(zona_info), zona_info)
                    zonas[zona_actual].append(linea.rstrip('\n'))
                elif zona_actual:
                    zonas[zona_actual].append(linea.rstrip('\n'))
                elif capturando_encabezado:
                    encabezado_general.append(linea.rstrip('\n'))

            if not zonas:
                st.warning("No se encontraron zonas en el archivo.")
            else:
                st.success(f"Se encontraron {len(zonas)} zonas. Generando PDFs...")

                pdf_files = []

                for zona, lineas in zonas.items():
                    def safe_filename(s: str) -> str:
                        s = re.sub(r'[<>:\\"/\\|\?\*]+', '', (s or "").strip())
                        return re.sub(r"\s+", '_', s) or 'sin_zona'

                    pdf = FPDF(orientation='L')
                    pdf.add_page()
                    pdf.set_auto_page_break(auto=True, margin=10)
                    pdf.set_font("Courier", size=8)

                    for l in encabezado_general:
                        if '\x0c' in l or '\f' in l:
                            l = l.replace('\x0c', '').replace('\f', '')
                        if l.strip():
                            pdf.multi_cell(0, 8, l.strip())

                    for l in lineas:
                        if '\x0c' in l or '\f' in l:
                            l = l.replace('\x0c', '').replace('\f', '')
                        if l.strip():
                            pdf.multi_cell(0, 8, l.strip())

                    pdf_output = pdf.output(dest='S')
                    if isinstance(pdf_output, bytearray):
                        pdf_bytes = bytes(pdf_output)
                    else:
                        pdf_bytes = pdf_output.encode('latin-1')

                    nombre_pdf = f"Planillas_Sueldos_{safe_filename(zona)}_{Periodo}.pdf"
                    pdf_files.append((nombre_pdf, pdf_bytes))

                zip_buffer = io.BytesIO()
                with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
                    for nombre_pdf, pdf_bytes in pdf_files:
                        zf.writestr(nombre_pdf, pdf_bytes)

                zip_bytes = zip_buffer.getvalue()

                st.download_button(
                    label="📥 Descargar ZIP con todos los PDFs",
                    data=zip_bytes,
                    file_name=f"Planillas_Sueldos_{Periodo}.zip",
                    mime="application/zip"
                )

                st.info(f"✅ Proceso finalizado. Total zonas procesadas: {len(zonas)}")

    except Exception as e:
        st.error(f"Ocurrió un error al procesar el archivo: {e}")

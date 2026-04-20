import streamlit as st
from fpdf import FPDF
import io

st.set_page_config(page_title="TXT a PDF Converter", layout="centered")
st.title("📄 Convertidor de TXT a PDF")
st.write("Sube un archivo de texto y descárgalo como PDF formateado.")

uploaded_file = st.file_uploader("Elige un archivo .txt", type="txt")

if uploaded_file is not None:
    try:
        stringio = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
        text_content = stringio.read()

        st.subheader("Vista previa del texto:")
        st.text_area("Contenido", text_content, height=200, key="preview")

        if st.button("Convertir a PDF", type="primary"):
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=12)

            try:
                encoded_text = text_content.encode('latin-1', 'replace').decode('latin-1')
            except Exception as e:
                encoded_text = text_content

            pdf.multi_cell(0, 10, encoded_text)

            pdf_output = pdf.output(dest='S')
            if isinstance(pdf_output, bytearray):
                pdf_bytes = bytes(pdf_output)
            else:
                pdf_bytes = pdf_output.encode('latin-1')

            st.success("¡PDF generado exitosamente!")

            st.download_button(
                label="📥 Descargar PDF",
                data=pdf_bytes,
                file_name="documento_convertido.pdf",
                mime="application/pdf"
            )

    except Exception as e:
        st.error(f"Ocurrió un error al procesar el archivo: {e}")

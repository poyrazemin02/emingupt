import streamlit as st
from google import genai
from google.genai import types
from pypdf import PdfReader
import docx
from gtts import gTTS
from PIL import Image
import io
import time

# 1. Sayfa ve Marka Ayarları
st.set_page_config(
    page_title="EminGpt - Yerli ve Milli Yapay Zeka",
    page_icon="🇹🇷",
    layout="centered"
)

st.title("🇹🇷 EminGpt")
st.caption("Emin olabileceğiniz yerli ve milli yapay zeka")
st.divider()

# 2. API Anahtarı Yönetimi (Hem Streamlit Secrets hem Manuel Giriş Destekli)
varsayilan_api = st.secrets.get("GEMINI_API_KEY", "") if "GEMINI_API_KEY" in st.secrets else ""

with st.sidebar:
    st.header("⚙️ EminGpt Kontrol Paneli")
    api_input = st.text_input("Gemini API Anahtarı", value=varsayilan_api, type="password")
    
    st.divider()
    st.subheader("📄 Belge Analizi")
    yuklenen_dosya = st.file_uploader("PDF, Word veya TXT yükle", type=["pdf", "docx", "txt"])
    
    st.divider()
    sesli_yanit = st.toggle("🔊 Yanıtları Sesli Oku", value=True)
    
    if st.button("🗑️ Sohbeti Temizle"):
        st.session_state.messages = []
        st.session_state.pop("chat", None)
        st.rerun()

if not api_input:
    st.warning("👈 Devam etmek için sol menüden geçerli bir Gemini API anahtarı girin.")
    st.stop()

client = genai.Client(api_key=api_input)

# 3. Yardımcı Fonksiyonlar
def dosya_metni_oku(dosya):
    metin = ""
    if dosya.name.endswith(".pdf"):
        okuyucu = PdfReader(dosya)
        for sayfa in okuyucu.pages:
            metin += sayfa.extract_text() or ""
    elif dosya.name.endswith(".docx"):
        belge = docx.Document(dosya)
        for paragraf in belge.paragraphs:
            metin += paragraf.text + "\n"
    elif dosya.name.endswith(".txt"):
        metin = dosya.read().decode("utf-8")
    return metin

def sese_cevir(metin):
    temiz_metin = metin.replace("*", "").replace("#", "")
    tts = gTTS(text=temiz_metin, lang="tr")
    ses_verisi = io.BytesIO()
    tts.write_to_fp(ses_verisi)
    ses_verisi.seek(0)
    return ses_verisi

# 4. Sekmeli Arayüz (Sohbet, Görsel Üretimi, Video Üretimi)
tab_sohbet, tab_gorsel, tab_video = st.tabs(["💬 Akıllı Sohbet & Ses", "🎨 Görsel Üret", "🎬 Video Üret"])

# --- SEKME 1: SOHBET, SES VE DOSYA ANALİZİ ---
with tab_sohbet:
    if "chat" not in st.session_state:
        st.session_state.chat = client.chats.create(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Sen EminGpt'sin. Sloganı 'Emin olabileceğiniz yerli ve milli yapay zeka' olan, "
                    "Türkçe diline ve kültürüne hakim, yardımsever, zeki ve güvenilir bir yapay zeka asistanısın."
                ),
                temperature=0.7,
            )
        )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for mesaj in st.session_state.messages:
        with st.chat_message(mesaj["role"]):
            st.markdown(mesaj["content"])

    ses_kaydi = st.audio_input("🎤 Mikrofonla Konuş")
    yazili_mesaj = st.chat_input("EminGpt'ye bir şey sor...")

    kullanici_girdisi = yazili_mesaj if yazili_mesaj else ses_kaydi
    girdi_turu = "metin" if yazili_mesaj else ("ses" if ses_kaydi else None)

    if kullanici_girdisi:
        dosya_baglami = ""
        if yuklenen_dosya:
            icerik = dosya_metni_oku(yuklenen_dosya)
            dosya_baglami = f"\n\n[Yüklenen '{yuklenen_dosya.name}' Dosyası İçeriği]:\n{icerik}\n"

        with st.chat_message("user"):
            if girdi_turu == "metin":
                st.markdown(kullanici_girdisi)
                st.session_state.messages.append({"role": "user", "content": kullanici_girdisi})
            else:
                st.markdown("🎤 *(Sesli mesaj gönderildi)*")
                st.session_state.messages.append({"role": "user", "content": "🎤 *(Sesli mesaj gönderildi)*"})

        with st.chat_message("assistant"):
            with st.spinner("EminGpt düşünüyor..."):
                if girdi_turu == "metin":
                    response = st.session_state.chat.send_message(kullanici_girdisi + dosya_baglami)
                else:
                    ses_baytlari = kullanici_girdisi.read()
                    istek_parcalari = [
                        types.Part.from_bytes(data=ses_baytlari, mime_type="audio/wav"),
                        "Bu ses kaydını dinle ve Türkçe yanıtla." + dosya_baglami
                    ]
                    response = st.session_state.chat.send_message(istek_parcalari)

                yanit_metni = response.text
                st.markdown(yanit_metni)
                st.session_state.messages.append({"role": "assistant", "content": yanit_metni})

                if sesli_yanit:
                    st.audio(sese_cevir(yanit_metni), format="audio/mp3", autoplay=True)

# --- SEKME 2: KALİTELİ GÖRSEL ÜRETİMİ (IMAGEN 3) ---
with tab_gorsel:
    st.subheader("🎨 Hayalindeki Görseli Çizdir")
    gorsel_istegi = st.text_area("Nasıl bir görsel oluşturmak istersin?", placeholder="Örn: İstanbul Boğazı'nda gün batımında fütüristik bir Türk gemisi, sinematik ışıklandırma...")
    oran = st.selectbox("En-Boy Oranı", ["1:1", "16:9", "9:16", "4:3"])
    
    if st.button("Görsel Oluştur", type="primary"):
        if gorsel_istegi:
            with st.spinner("EminGpt görseli çiziyor..."):
                try:
                    sonuc = client.models.generate_images(
                        model="imagen-3.0-generate-002",
                        prompt=gorsel_istegi,
                        config=types.GenerateImagesConfig(
                            number_of_images=1,
                            aspect_ratio=oran,
                        )
                    )
                    for gorsel in sonuc.generated_images:
                        img = Image.open(io.BytesIO(gorsel.image.image_bytes))
                        st.image(img, caption=gorsel_istegi, use_container_width=True)
                except Exception as e:
                    st.error(f"Görsel oluşturulurken hata oluştu (API planınızı kontrol edin): {e}")
        else:
            st.warning("Lütfen önce bir görsel tarifi yazın.")

# --- SEKME 3: VİDEO ÜRETİMİ (VEO) ---
with tab_video:
    st.subheader("🎬 Yapay Zeka ile Video Üret")
    st.info("Not: Video üretimi yüksek işlem gücü gerektirir ve tamamlanması 1-2 dakika sürebilir.")
    video_istegi = st.text_area("Sahneyi tarif et:", placeholder="Örn: Kapadokya semalarında süzülen rengarenk sıcak hava balonları, drone çekimi, 4k...")
    
    if st.button("Video Oluştur", type="primary"):
        if video_istegi:
            with st.spinner("EminGpt videoyu hazırlıyor, lütfen bekleyin..."):
                try:
                    islem = client.models.generate_videos(
                        model="veo-2.0-generate-001",
                        prompt=video_istegi,
                        config=types.GenerateVideosConfig(aspect_ratio="16:9")
                    )
                    while not islem.done:
                        time.sleep(10)
                        islem = client.operations.get(islem)
                    
                    video_dosyasi = islem.response.generated_videos[0].video
                    client.files.download(file=video_dosyasi)
                    video_dosyasi.save("emingupt_video.mp4")
                    st.video("emingupt_video.mp4")
                except Exception as e:
                    st.error(f"Video oluşturulurken hata oluştu (Veo erişimi olan bir API anahtarı gerekir): {e}")
        else:
            st.warning("Lütfen bir video sahnesi tarif edin.")

# 5. Alt Bilgi (Footer)
st.divider()
st.markdown("<center><small>© 2026 EminGpt - Emin olabileceğiniz yerli ve milli yapay zeka</small></center>", unsafe_allow_html=True)

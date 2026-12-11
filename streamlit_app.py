import glob, os, shutil, tempfile
import cv2, numpy as np, streamlit as st, yt_dlp
from fpdf import FPDF

st.set_page_config(page_title="Videodan Slayt PDF", page_icon="📑")
st.title("📑 Videodan slayt PDF'i")
st.write("YouTube linkini yapıştır, ekran değiştikçe kare yakalayıp tek PDF yapayım.")

url = st.text_input("YouTube linki")
aralik = st.selectbox("Kaç saniyede bir kontrol edilsin?", [4, 10, 30, 60], index=1,
                      help="Uzun videolarda büyük değer seç.")
hassas = st.slider("Değişiklik hassasiyeti (küçük = daha çok slayt)", 5, 40, 15)

if st.button("Başlat", type="primary") and url:
    tmp = tempfile.mkdtemp()
    try:
        durum = st.empty()
        durum.info("⏳ 1/3 Video indiriliyor...")
        opts = {"format": "bestvideo[height<=360]/best[height<=360]/worst",
                "outtmpl": os.path.join(tmp, "video.%(ext)s"), "quiet": True}
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        video = glob.glob(os.path.join(tmp, "video.*"))[0]

        durum.info("🔍 2/3 Ekranlar taranıyor...")
        cap = cv2.VideoCapture(video)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        adim = int(fps * aralik)
        bar = st.progress(0)
        sayac = st.empty()
        onceki, resimler, k = None, [], 0
        while k < toplam:
            cap.set(cv2.CAP_PROP_POS_FRAMES, k)
            ok, kare = cap.read()
            if not ok:
                break
            gri = cv2.resize(cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY), (320, 180))
            if onceki is None or np.mean(np.abs(gri.astype("float") - onceki.astype("float"))) > hassas:
                yol = os.path.join(tmp, f"s_{len(resimler):05d}.jpg")
                cv2.imwrite(yol, kare)
                resimler.append(yol)
                onceki = gri
            k += adim
            bar.progress(min(k / toplam, 1.0))
            sayac.write(f"📸 {len(resimler)} slayt yakalandı")
        cap.release()

        if not resimler:
            durum.error("Hiç slayt yakalanamadı. Hassasiyeti düşürmeyi dene.")
        else:
            durum.info(f"📄 3/3 {len(resimler)} slayt PDF yapılıyor...")
            pdf = FPDF(orientation="L", unit="mm", format="A4")
            for r in resimler:
                pdf.add_page()
                pdf.image(r, x=0, y=0, w=297, h=210)
            veri = bytes(pdf.output())
            durum.success(f"✅ Tamam! {len(resimler)} slayt.")
            st.download_button("📥 PDF'i indir", veri, "Ders_Slaytlari.pdf", "application/pdf")
            st.image(resimler[:6], caption=[f"Slayt {i+1}" for i in range(min(6, len(resimler)))])
    except Exception as e:
        st.error(f"Hata: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

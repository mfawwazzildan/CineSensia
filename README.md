# CineSensia — Dashboard interaktif

## Mulai (Windows, tanpa mengetik command)
1. Ekstrak ZIP. Jangan menjalankan file dari dalam ZIP.
2. Buka folder `CineSensia_Dashboard`, klik dua kali `Buka CineSensia.bat`. Alternatif: `Buka CineSensia (minimized).vbs` jika Windows mengizinkan Windows Script Host.
3. Browser akan terbuka otomatis setelah server lokal siap. Jika perlu pemasangan library pertama kali, launcher akan memakai internet untuk membuat `.runtime` terisolasi. Python 3 harus sudah terpasang. Launcher mencoba memakai Python saat ini, virtual environment sekitar folder, atau kernel Jupyter terdaftar yang kompatibel terlebih dahulu; tidak memasang ulang library jika kandidat sudah memenuhi kebutuhan.
4. Biarkan jendela launcher terbuka selama dashboard dipakai. Tutup jendela saat selesai. Bila instalasi gagal, buka versi .bat untuk membaca pesan error. Jika VBS diblokir, gunakan .bat; jangan menonaktifkan perlindungan Windows.

## Isi
- `app.py`: UI Streamlit, grafik Plotly, pencarian dan filter, detail, komparasi, analisis tren, sentimen serta TextBlob demo.
- `data_model.py`: pemuatan CSV, filtering, agregasi, dan integrasi data.
- `data/`: tabel hasil notebook dan tautan poster dari search-index. Tidak mengandung teks ulasan mentah atau file gambar.
- `requirements.txt`: dependensi. `.streamlit/config.toml`: tema gelap dan konfigurasi lokal.


## Sumber dan hak penggunaan
Celluloid, manifest 30 November 2026. https://celluloidscore.com/about/data/ ; https://celluloidscore.com/about/editorial-policy/ ; https://creativecommons.org/licenses/by/4.0/ . Data transformasi dan prediksi berasal dari CineSensia.ipynb; nama reviewer dan tautan sumber disimpan. CC BY 4.0 hanya untuk materi yang dicakup oleh penerbit. Poster milik pemegang hak masing-masing, dimuat online dari URL dataset; tidak dibundel. Matikan opsi poster jika izin publikasi tidak jelas atau jika offline. Sebelum redistribusi publik, verifikasi hak data dan poster. Label sentimen belum tervalidasi manusia; bukan sentimen audiens dan bukan ukuran akurasi.

## Status uji
Kode dikompilasi dan operasi data diuji terhadap CSV asli. Lingkungan penyusunan tidak memiliki Streamlit sehingga tampilan browser dan launcher Windows belum diuji langsung; uji lokal diperlukan. Tidak ada klaim bahwa poster online pasti tersedia.

from html import escape
from urllib.parse import urlparse
import math
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from textblob import TextBlob
from data_model import (
    DATA,
    load_data,
    filter_movies,
    sort_movies,
    group_stats,
    distribution,
    label,
    csv_bytes,
    LABELS,
    COLORS,
)

st.set_page_config(
    page_title='CineSensia | Cinema Intelligence',
    page_icon='\U0001F3AC',
    layout='wide',
    initial_sidebar_state='expanded',
)

GOLD = '#EFC47D'
TEAL = '#4DD8A6'
MUTED = '#A6ACC0'
SHOW_POSTERS = True

CSS_BLOCK = """<style>
.block-container{max-width:1450px;padding-top:2.1rem;padding-bottom:3rem}
[data-testid="stSidebar"]{border-right:1px solid #283043}
[data-testid="stMetric"]{background:#151D2C;border:1px solid #283043;border-radius:15px;padding:16px 18px;min-height:115px}
[data-testid="stMetricValue"]{color:#EFC47D;font-size:2rem}
.hero{background:radial-gradient(ellipse at 86% 20%,#70502b55,transparent 48%),linear-gradient(115deg,#1c2639,#0c1423 75%);border:1px solid #394050;border-radius:24px;padding:35px 36px;margin-bottom:22px;position:relative;overflow:hidden}
.hero:after{content:'\u25C9';position:absolute;right:4%;top:-68px;font-size:240px;color:#efc47d12;pointer-events:none}
.kicker{color:#EFC47D;letter-spacing:.18em;font-size:.75rem;font-weight:700;text-transform:uppercase}
.hero h1{font-size:clamp(2rem,4vw,3.5rem);line-height:1.08;letter-spacing:-.045em;margin:.5rem 0 .7rem;color:#F1F3F9}
.hero p{max-width:760px;color:#b9c1d0;font-size:1.02rem;margin:0;line-height:1.65}
.poster{aspect-ratio:2/3;background-color:#202a3c;background-image:linear-gradient(145deg,#25354d,#121a29);background-position:center;background-size:cover;border-radius:12px;border:1px solid #394253;overflow:hidden;display:flex;align-items:flex-end;justify-content:center}
.poster-placeholder{position:relative;background:radial-gradient(ellipse at 90% 10%,#efc47d35,transparent 55%),linear-gradient(150deg,#293a50,#111927 70%);flex-direction:column;align-items:center;justify-content:center;padding:16px;text-align:center;gap:12px}.poster-placeholder .film-symbol{font-size:2.4rem;color:#efc47d;line-height:1}.poster-placeholder .cover-title{font-size:clamp(.85rem,1.4vw,1.25rem);font-weight:700;line-height:1.2;color:#f1f3f9;overflow-wrap:anywhere;max-width:100%}.poster-placeholder .cover-year{color:#efc47d;letter-spacing:.18em;font-size:.85rem}.poster-placeholder .cover-kicker{font-size:.61rem;letter-spacing:.2em;color:#a6acc0}.poster span{color:#f3f5fa;text-align:center;font-size:.72rem;background:#0b101bd9;padding:7px 6px;width:100%;line-height:1.2}
.filmname{font-weight:700;font-size:1rem;line-height:1.32;min-height:2.65rem;margin:9px 0 3px;overflow-wrap:anywhere}
.filminfo{color:#a6acc0;font-size:.79rem;line-height:1.4;min-height:2.4rem}
.score{font-size:.85rem;color:#EFC47D;font-weight:700;margin:6px 0 4px}
.smallnote{color:#a6acc0;font-size:.82rem}
[data-testid="stButton"] button{border-radius:9px}
</style>"""

st.markdown(CSS_BLOCK, unsafe_allow_html=True)


@st.cache_data
def data():
    return load_data()


try:
    movies, reviews = data()
except Exception as exc:
    st.error(f'Gagal memuat dataset aplikasi: {exc}')
    st.stop()

hist = movies[movies['release_year'].between(1926, 2025)].copy()
all_genres = sorted({g for gs in movies['genre_list'] for g in gs})


def hero(kicker, title, desc):
    st.markdown(
        f'<section class="hero"><div class="kicker">{escape(kicker)}</div><h1>{escape(title)}</h1><p>{escape(desc)}</p></section>',
        unsafe_allow_html=True,
    )


def fmt_score(x):
    return 'Belum ada skor' if pd.isna(x) else f'{x:.0f}/100'


def fmt_sent(x):
    return 'Belum dianalisis' if pd.isna(x) else f'{x:+.3f} \u00b7 {label(x)}'


def poster(row, show=True):
    url = '' if pd.isna(getattr(row, 'poster_url', '')) else str(row.poster_url)
    u = urlparse(url)
    ok = (
        show
        and u.scheme == 'https'
        and u.netloc == 'celluloidscore.com'
        and u.path.startswith('/posters/')
        and all(c not in url for c in ['"', "'", '(', ')', '<', '>', '\\', ';'])
    )
    yr_val = 0 if pd.isna(row.release_year) else int(row.release_year)
    if ok:
        style = f' style="background-image:url(\'{escape(url, quote=True)}\'),linear-gradient(145deg,#25354d,#121a29)"'
        st.markdown(
            f'<div class="poster"{style}><span>{escape(str(row.title))} \u00b7 {yr_val}</span></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="poster poster-placeholder"><div class="cover-kicker">CINESENSIA COLLECTION</div><div class="film-symbol">\u25C8</div><div class="cover-title">{escape(str(row.title))}</div><div class="cover-year">{yr_val}</div></div>',
            unsafe_allow_html=True,
        )


def chart(fig, key, height=360):
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#dbe2ef', size=12),
        margin=dict(l=12, r=15, t=20, b=20),
        height=height,
        legend=dict(orientation='h', y=-.2),
        colorway=[GOLD, TEAL, '#9D9DEB', '#FA7885'],
    )
    fig.update_xaxes(gridcolor='#293346', zerolinecolor='#3f485a')
    fig.update_yaxes(gridcolor='#293346', zerolinecolor='#3f485a')
    st.plotly_chart(fig, use_container_width=True, key=f'chart_{key}', config={'displaylogo': False, 'scrollZoom': False})


def go_page(page, movie_id=None):
    if movie_id is not None:
        st.session_state['detail_id'] = movie_id
    st.session_state['nav'] = page


def movie_cards(d, prefix, ncol=4):
    if d.empty:
        st.info('Tidak ada film sesuai filter. Coba ubah pencarian atau rentang tahun.')
        return
    for start in range(0, len(d), ncol):
        cols = st.columns(ncol)
        for col, (_, row) in zip(cols, d.iloc[start:start + ncol].iterrows()):
            with col:
                poster(row, SHOW_POSTERS)
                yr_val = 0 if pd.isna(row.release_year) else int(row.release_year)
                st.markdown(
                    f'<div class="filmname">{escape(str(row.title))}</div><div class="filminfo">{yr_val} \u00b7 {escape(str(row.genre))}</div><div class="score">\u2605 {escape(fmt_score(row.celluloid_score))}</div>',
                    unsafe_allow_html=True,
                )
                st.button(
                    'Lihat detail',
                    key=f'{prefix}-{row.movie_id}',
                    use_container_width=True,
                    on_click=go_page,
                    args=('Detail film', row.movie_id),
                )


def donut(r, key):
    ds = distribution(r)
    if len(r) == 0:
        st.info('Belum ada ulasan untuk pilihan ini.')
        return
    fig = px.pie(
        ds,
        names='sentiment',
        values='count',
        hole=.7,
        color='sentiment',
        color_discrete_map=COLORS,
        category_orders={'sentiment': LABELS},
    )
    fig.update_traces(
        textposition='inside',
        textinfo='percent',
        hovertemplate='%{label}: %{value} artikel (%{percent})<extra></extra>',
    )
    fig.add_annotation(text=f'<b>{len(r):,}</b><br>ulasan', x=.5, y=.5, showarrow=False, font_size=18)
    chart(fig, key, 330)


def download_movies(d, key):
    st.download_button(
        'Unduh CSV hasil filter',
        csv_bytes(
            d,
            [
                'movie_id',
                'title',
                'release_year',
                'director',
                'genre',
                'celluloid_score',
                'sentiment_score',
                'sentiment_label',
                'review_count',
                'source_url',
            ],
        ),
        file_name='cinesensia_films.csv',
        mime='text/csv',
        key=key,
    )


with st.sidebar:
    st.markdown('### \U0001F3AC CineSensia')
    page = st.radio(
        'Navigasi',
        ['Beranda', 'Eksplorasi film', 'Detail film', 'Analisis tren', 'Sentimen & NLP', 'Metodologi'],
        key='nav',
        label_visibility='collapsed',
    )
    st.divider()
    st.caption('Snapshot: 30 November 2026.')
    st.markdown('[Sumber data Celluloid](https://celluloidscore.com/about/data/)')

if page == 'Beranda':
    hero(
        '01 / Overview',
        'Discover cinema. Understand sentiment.',
        'Jelajahi katalog film, temukan judul pilihan, dan pahami opini kritikus melalui data. CineSensia menghubungkan metadata perfilman, rating, dan estimasi sentimen NLP.',
    )
    c = st.columns(4)
    c[0].metric('Judul dalam katalog', f'{len(movies):,}')
    c[1].metric('Film memiliki skor', f'{movies["celluloid_score"].count():,}')
    c[2].metric('Ringkasan ulasan', f'{len(reviews):,}')
    pos_rate = (reviews['sentiment_label'] == 'Positive').mean() if len(reviews) and 'sentiment_label' in reviews.columns else 0.0
    c[3].metric('Sentimen positif', f'{pos_rate:.1%}')
    st.caption('Katalog mencakup tahun mendatang. Analisis sentimen hanya mencakup sampel historis Inggris 1926\u20132025 dan belum divalidasi manusia.')
    st.subheader('Pilihan teratas historis')
    st.caption('1926\u20132025 \u00b7 diurutkan menurut Celluloid Score, seri diurutkan alfabetis.')
    movie_cards(sort_movies(hist.dropna(subset=['celluloid_score']), 'Rating tertinggi').head(4), 'home')
    st.button('Jelajahi seluruh katalog \u2192', on_click=go_page, args=('Eksplorasi film',), type='primary')
    st.divider()
    a, b = st.columns([1.2, 1])
    with a:
        st.subheader('Katalog berdasarkan dekade')
        stats = group_stats(hist, 'decade')
        stats['dekade'] = stats['decade'].astype(str) + '-an'
        fig = go.Figure([
            go.Bar(name='Judul', x=stats['dekade'], y=stats['films'], marker_color='#52647E'),
            go.Bar(name='Ber-rating', x=stats['dekade'], y=stats['rated'], marker_color=GOLD),
        ])
        fig.update_layout(barmode='overlay')
        chart(fig, 'home_decade', 330)
    with b:
        st.subheader('Sentimen kritikus')
        donut(reviews, 'home_donut')
    cur = movies[movies['release_year'].eq(2026)]
    st.info(f'Catatan 2026: {len(cur)} judul, hanya {cur["celluloid_score"].count()} memiliki skor. CineSensia tidak menyimpulkan Top 10 tahun 2026 dari cakupan ini.')

elif page == 'Eksplorasi film':
    hero(
        '02 / Movie explorer',
        'Temukan film favoritmu.',
        'Cari judul atau sutradara, saring genre, tahun, rating, dan estimasi sentimen. Pilih film untuk membuka detailnya.',
    )
    query = st.text_input(
        'Cari film atau sutradara',
        placeholder='Contoh: Interstellar, Parasite, Christopher Nolan',
        key='search',
    )
    yr_min = int(movies['release_year'].min()) if not movies['release_year'].dropna().empty else 1926
    yr_max = int(movies['release_year'].max()) if not movies['release_year'].dropna().empty else 2026
    a, b = st.columns([1, 1])
    with a:
        years = st.slider('Rentang tahun', yr_min, yr_max, (yr_min, yr_max), key='explore_years')
    with b:
        genres = st.multiselect('Genre (salah satu cocok)', all_genres, key='explore_genres')
    a, b, c = st.columns(3)
    with a:
        rated_only = st.checkbox('Hanya film ber-rating', key='explore_rated')
    with b:
        min_score = st.slider('Skor minimum (0 = semua)', 0, 100, 0, key='explore_score')
    with c:
        sentiments = st.multiselect('Sentimen rata-rata film', LABELS + ['No data'], key='explore_sent')
    a, b = st.columns([2, 1])
    with a:
        order = st.selectbox('Urutkan', ['Rating tertinggi', 'Tahun terbaru', 'Judul A\u2013Z', 'Sentimen tertinggi'])
    with b:
        mode = st.radio('Tampilan', ['Galeri', 'Tabel'], horizontal=True)
    d = sort_movies(filter_movies(movies, query, years, genres, rated_only, min_score, sentiments), order)
    st.markdown(f'**{len(d):,} judul ditemukan** \u00b7 {d["celluloid_score"].count():,} memiliki skor')
    if d.empty:
        st.warning('Tidak ada hasil. Coba hapus filter atau perpendek kata kunci.')
    elif mode == 'Galeri':
        n = 12
        pages = max(1, math.ceil(len(d) / n))
        p = st.number_input('Halaman', min_value=1, max_value=pages, value=1, step=1, key='gallery_page')
        p = min(int(p), pages)
        st.caption(f'Menampilkan {(p - 1) * n + 1}\u2013{min(p * n, len(d))} dari {len(d)} judul \u00b7 halaman {p}/{pages}')
        movie_cards(d.iloc[(p - 1) * n:p * n], 'gallery')
    else:
        st.dataframe(
            d[['title', 'release_year', 'director', 'genre', 'celluloid_score', 'sentiment_label', 'review_count']],
            hide_index=True,
            use_container_width=True,
        )
    if not d.empty:
        download_movies(d, 'explore_csv')

elif page == 'Detail film':
    hero(
        '03 / Film dossier',
        'Di balik setiap judul.',
        'Metadata, skor sumber, dan ringkasan estimasi sentimen untuk satu film. Semua nilai kosong ditampilkan sebagai belum tersedia.',
    )
    lookup = movies.set_index('movie_id')
    ids = movies.sort_values(['title', 'release_year'])['movie_id'].tolist()
    initial = st.session_state.get('detail_id', 'interstellar-2014')
    initial = initial if initial in ids else (ids[0] if ids else '')
    if not ids:
        st.info('Data film belum tersedia.')
        st.stop()

    def film_label(k):
        x = lookup.loc[k]
        if isinstance(x, pd.DataFrame):
            x = x.iloc[0]
        return f'{x.title} ({x.release_year})'

    chosen = st.selectbox('Cari atau pilih film', ids, index=ids.index(initial), format_func=film_label, key='detail_pick')
    row = movies.loc[movies['movie_id'].eq(chosen)].iloc[0]
    rr = reviews[reviews['movie_id'].eq(chosen)] if 'movie_id' in reviews.columns else pd.DataFrame()
    a, b = st.columns([1, 3])
    with a:
        poster(row, SHOW_POSTERS)
    with b:
        st.title(row.title)
        st.caption(f'{row.release_year} \u00b7 {row.genre}')
        st.write(f'Sutradara: {row.director}')
        m = st.columns(3)
        m[0].metric('Celluloid Score', fmt_score(row.celluloid_score))
        m[1].metric('Polaritas rata-rata', '\u2014' if pd.isna(row.sentiment_score) else f'{row.sentiment_score:+.3f}')
        m[2].metric('Ulasan dianalisis', int(row.review_count))
        st.write('Estimasi sentimen:', fmt_sent(row.sentiment_score))
        if pd.notna(row.release_year) and int(row.release_year) >= 2026:
            st.caption('Tahun terbaru/mendatang dalam katalog; tidak termasuk sampel NLP historis. Tahun bukan bukti bahwa film telah tayang.')
        if pd.notna(getattr(row, 'source_url', None)):
            st.link_button('Buka halaman film di Celluloid', str(row.source_url))
    st.subheader('Jejak ulasan')
    if rr.empty:
        st.info('Tidak ada ringkasan ulasan yang memenuhi kriteria NLP untuk film ini. Ini bukan berarti film tidak memiliki ulasan atau sentimennya netral.')
    else:
        st.dataframe(
            rr[['reviewer', 'review_type', 'language', 'sentiment_score', 'sentiment_label', 'review_url']],
            hide_index=True,
            use_container_width=True,
            column_config={
                'review_url': st.column_config.LinkColumn('Sumber ulasan', display_text='Buka artikel'),
                'sentiment_score': st.column_config.NumberColumn('Polaritas', format='%.3f'),
            },
        )
        st.caption('Label per artikel merupakan estimasi TextBlob; polaritas film adalah rata-rata artikel. Bukan sentimen audiens atau label tervalidasi.')
    st.subheader('Film lain dengan genre serupa')
    sim = filter_movies(movies, genres=row.genre_list, rated_only=True)
    sim = sim[sim['movie_id'].ne(chosen)]
    movie_cards(sort_movies(sim, 'Rating tertinggi').head(4), 'related')
    st.caption('Rekomendasi sederhana berdasarkan kesamaan genre dan rating, bukan model personalisasi.')

elif page == 'Analisis tren':
    hero(
        '04 / Movie analytics',
        'Membaca pola perfilman.',
        'Ranking, tren dekade, genre dan sutradara dihitung ulang berdasarkan filter; bukan statistik produksi seluruh industri.',
    )
    yr = st.slider('Periode historis', 1926, 2025, (1926, 2025))
    gg = st.multiselect('Genre', all_genres, key='filter_trend_genres')
    d = filter_movies(hist, years=yr, genres=gg)
    r = d.dropna(subset=['celluloid_score'])
    c = st.columns(3)
    c[0].metric('Judul', len(d))
    c[1].metric('Ber-rating', len(r))
    c[2].metric('Rata-rata skor', '\u2014' if r.empty else f'{r["celluloid_score"].mean():.2f}')
    if d.empty:
        st.info('Tidak ada data dalam filter.')
    else:
        t1, t2, t3 = st.tabs(['Ranking & abad', 'Tren dekade', 'Genre & sutradara'])
        with t1:
            century = st.radio('Abad', ['Semua', '20', '21'], horizontal=True)
            n = st.selectbox('Jumlah ranking', [5, 10, 20], index=1)
            x = r if century == 'Semua' else r[r['century'].eq(int(century))]
            x = sort_movies(x, 'Rating tertinggi').head(n).copy()
            x['film'] = x['title'].astype(str) + ' (' + x['release_year'].astype(str) + ')'
            if x.empty:
                st.info('Tidak ada skor untuk periode ini.')
            else:
                fig = px.bar(
                    x,
                    x='celluloid_score',
                    y='film',
                    orientation='h',
                    range_x=[0, 100],
                    color_discrete_sequence=[GOLD],
                    text='celluloid_score',
                )
                fig.update_yaxes(autorange='reversed')
                chart(fig, 'top_movies', max(330, len(x) * 31))
                st.dataframe(x[['title', 'release_year', 'genre', 'celluloid_score']], hide_index=True, use_container_width=True)
        with t2:
            x = group_stats(d, 'decade')
            x['dekade'] = x['decade'].astype(str) + '-an'
            x['coverage'] = 100 * x['rated'] / x['films'].replace(0, 1)
            st.subheader('Jumlah judul dan skor tersedia')
            fig = go.Figure([
                go.Bar(name='Judul', x=x['dekade'], y=x['films'], marker_color='#52647E'),
                go.Bar(name='Ber-rating', x=x['dekade'], y=x['rated'], marker_color=GOLD),
            ])
            fig.update_layout(barmode='overlay')
            chart(fig, 'trend_count')
            st.subheader('Cakupan data')
            cv = (
                d.assign(has_score=d['celluloid_score'].notna(), has_review=d['review_count'].gt(0))
                .groupby('decade', as_index=False)[['has_score', 'has_review']]
                .mean()
            )
            cv['has_score'] = cv['has_score'] * 100
            cv['has_review'] = cv['has_review'] * 100
            cv['dekade'] = cv['decade'].astype(str) + '-an'
            chart(
                px.line(
                    cv,
                    x='dekade',
                    y=['has_score', 'has_review'],
                    markers=True,
                    range_y=[0, 100],
                    labels={'value': 'Cakupan (%)', 'variable': 'Data tersedia'},
                ),
                'trend_coverage',
            )
            st.caption('Cakupan per dekade, bukan ukuran representativitas katalog.')
            st.subheader('Rata-rata Celluloid Score')
            chart(px.line(x, x='dekade', y='mean_score', markers=True, range_y=[0, 100]), 'trend_mean')
            st.dataframe(x.round(2), hide_index=True, use_container_width=True)
        with t3:
            a, b = st.columns(2)
            for col, field, default in [(a, 'genre', 10), (b, 'director', 5)]:
                with col:
                    st.subheader('Genre' if field == 'genre' else 'Sutradara')
                    minimum = st.number_input(
                        'Minimal film ber-rating',
                        min_value=1,
                        max_value=100,
                        value=default,
                        key='filter_trend_min_' + field,
                    )
                    base = d[d['release_year'].ge(2001)] if field == 'genre' else d
                    if field == 'genre':
                        st.caption('Genre mengikuti Q4 notebook: 2001\u20132025, sesuai filter tambahan.')
                    x = group_stats(base, field)
                    x = x[x['rated'].ge(minimum)].sort_values(['mean_score', field], ascending=[False, True]).head(15)
                    if x.empty:
                        st.info('Tidak ada kategori memenuhi batas minimum.')
                    else:
                        fig = px.bar(
                            x,
                            x='mean_score',
                            y=field,
                            orientation='h',
                            range_x=[0, 100],
                            hover_data=['films', 'rated'],
                            color_discrete_sequence=[GOLD],
                        )
                        fig.update_yaxes(autorange='reversed')
                        chart(fig, 'trend_rank_' + field, max(350, len(x) * 30))
                        st.dataframe(x.round(2), hide_index=True, use_container_width=True)
        download_movies(d, 'trends_csv')

elif page == 'Sentimen & NLP':
    hero(
        '05 / Sentiment intelligence',
        'Memahami opini, bukan sekadar skor.',
        'Jelajahi distribusi estimasi sentimen, keterkaitannya dengan rating, dan uji TextBlob secara langsung pada teks Inggris.',
    )
    yr = st.slider('Periode film', 1926, 2025, (1926, 2025), key='sent_year')
    threshold = st.select_slider(
        'Threshold polaritas',
        options=[.025, .05, .10],
        value=.05,
        help='0,05 adalah baseline notebook; perubahan di sini adalah eksperimen sensitivitas, bukan optimasi akurasi.',
    )
    r = reviews[reviews['release_year'].between(*yr)].copy() if not reviews.empty else pd.DataFrame()
    if not r.empty and 'sentiment_score' in r.columns:
        r['sentiment_label'] = r['sentiment_score'].map(lambda x: label(x, threshold))
    ds = distribution(r)
    c = st.columns(4)
    c[0].metric('Artikel', len(r))
    for i, (_, x) in enumerate(ds.iterrows(), 1):
        c[i].metric(x.sentiment, f'{x.percentage:.1f}%' if len(r) else '\u2014', f'{x["count"]} artikel', delta_color='off')
    a, b = st.columns([1, 1.3])
    with a:
        st.subheader('Distribusi sentimen')
        donut(r, 'sent_donut')
    with b:
        st.subheader('Rating vs polaritas')
        if not r.empty and 'movie_id' in r.columns:
            agg = r.groupby('movie_id', as_index=False).agg(polarity=('sentiment_score', 'mean'))
            p = movies.merge(agg, on='movie_id').dropna(subset=['celluloid_score', 'polarity'])
            p['kelas'] = p['polarity'].map(lambda x: label(x, threshold))
        else:
            p = pd.DataFrame()
        if len(p) >= 2 and p['celluloid_score'].nunique() > 1 and p['polarity'].nunique() > 1:
            x, y = st.columns(2)
            x.metric('Pearson', f'{p["celluloid_score"].corr(p["polarity"]):.3f}')
            y.metric('Spearman', f'{p["celluloid_score"].corr(p["polarity"], method="spearman"):.3f}')
            fig = px.scatter(
                p,
                x='celluloid_score',
                y='polarity',
                color='kelas',
                color_discrete_map=COLORS,
                hover_name='title',
                hover_data=['release_year'],
                range_x=[0, 100],
                range_y=[-1, 1],
            )
            fig.add_hline(y=0, line_dash='dot', line_color=MUTED)
            chart(fig, 'sent_scatter', 330)
            st.caption(f'{len(p)} film unik ber-rating; rata-rata polaritas per film. Korelasi bukan kausalitas.')
        else:
            st.info('Pasangan data tidak cukup bervariasi untuk menghitung korelasi.')
    st.subheader('Kata & frasa dominan \u00b7 baseline notebook')
    st.caption('Agregat tetap untuk seluruh 527 ulasan, 1926\u20132025 dan threshold 0,05. Grafik ini tidak mengikuti filter di atas karena teks mentah tidak dibundel.')
    wa, wb = st.columns(2)
    with wa:
        word_label = st.selectbox('Kategori sentimen', LABELS, key='word_label')
    with wb:
        word_kind = st.radio('Jenis token', ['Unigram', 'Bigram'], horizontal=True, key='word_kind')
    word_csv = DATA / 'word_stats.csv'
    if word_csv.exists():
        w = pd.read_csv(word_csv)
        w = w[w['sentiment'].eq(word_label) & w['kind'].eq(word_kind)].sort_values('per_100_reviews', ascending=False)
        fig = px.bar(
            w,
            x='per_100_reviews',
            y='term',
            orientation='h',
            hover_data=['count'],
            color_discrete_sequence=[COLORS[word_label]],
            labels={'per_100_reviews': 'Kemunculan per 100 artikel', 'term': ''},
        )
        fig.update_yaxes(autorange='reversed')
        chart(fig, 'word_stats', 360)
    else:
        st.info('Data word_stats.csv tidak ditemukan.')
    st.divider()
    st.subheader('Sentiment Lab \u00b7 coba teksmu')
    with st.form('textlab'):
        text = st.text_area(
            'Masukkan opini film berbahasa Inggris',
            value='The acting was excellent, but the story was predictable.',
            max_chars=4000,
            height=110,
        )
        submitted = st.form_submit_button('Analisis sentimen', type='primary')
    if submitted:
        if not text.strip():
            st.warning('Masukkan teks terlebih dahulu.')
        else:
            s = TextBlob(text.strip()).sentiment
            cls = label(s.polarity, threshold)
            a, b, c = st.columns(3)
            a.metric('Polaritas', f'{s.polarity:+.3f}')
            b.metric('Label estimasi', cls)
            c.metric('Subjektivitas', f'{s.subjectivity:.3f}')
            fig = go.Figure(
                go.Indicator(
                    mode='gauge+number',
                    value=s.polarity,
                    gauge={
                        'axis': {'range': [-1, 1]},
                        'bar': {'color': COLORS[cls]},
                        'steps': [
                            {'range': [-1, -threshold], 'color': '#532d3a'},
                            {'range': [-threshold, threshold], 'color': '#4a5264'},
                            {'range': [threshold, 1], 'color': '#254c43'},
                        ],
                    },
                )
            )
            chart(fig, 'lab_gauge', 240)
    st.caption('TextBlob (PatternAnalyzer), bukan model yang dilatih sendiri. Uji teks tidak disimpan. Label dapat keliru pada sarkasme, negasi kompleks, atau opini campuran.')
    st.subheader('Data ulasan hasil filter')
    if not r.empty:
        st.dataframe(
            r[['review_id', 'reviewer', 'release_year', 'sentiment_score', 'sentiment_label', 'review_url']],
            hide_index=True,
            use_container_width=True,
            column_config={'review_url': st.column_config.LinkColumn('Sumber', display_text='Buka artikel')},
        )
        st.download_button(
            'Unduh hasil sentimen',
            csv_bytes(r, ['review_id', 'movie_id', 'reviewer', 'release_year', 'sentiment_score', 'sentiment_label', 'review_url']),
            file_name='cinesensia_sentiment.csv',
            mime='text/csv',
        )

else:
    hero(
        '06 / Methodology',
        'Transparansi data & metode.',
        'CineSensia adalah sistem eksplorasi data dan estimasi sentimen, bukan platform rating resmi atau representasi opini seluruh penonton.',
    )
    st.markdown("""### Alur analisis
1. Gathering dan assessment empat JSON dari Celluloid.
2. Cleaning metadata, ekstraksi tahun/genre/sutradara, dan integrasi slug film\u2013artikel.
3. Ekstraksi Quick verdict berbahasa Inggris untuk periode 1926\u20132025.
4. TextBlob (PatternAnalyzer), threshold \u00b10,05, agregasi per film.
5. EDA, ranking, Pearson/Spearman dan visualisasi interaktif.

### Batasan dan validasi
- Label positif, negatif dan netral merupakan **estimasi**, belum ada ground truth manusia. Persentase positif bukan akurasi.
- 45 sampel audit disiapkan di notebook; diperlukan anotasi dan evaluasi accuracy, precision, recall, F1 sebelum klaim kinerja.
- Katalog terkurasi, cakupan rating tidak merata. Rating kosong tidak diimputasi; tahun rilis tidak memastikan status tayang.
- Celluloid Score berasal dari penerbit, bukan skor buatan CineSensia. Rating dan ulasan mungkin berbagi sumber editorial.
- Filter dashboard dapat mengubah hasil dibanding notebook. Periode dan unit analisis selalu ditampilkan.

### Sumber dan atribusi
Dataset: **Celluloid**, snapshot manifest 30 November 2026. Data diolah menjadi tabel CSV oleh CineSensia. Penerbit menawarkan CC BY 4.0 untuk materi yang tercakup; materi pihak ketiga termasuk poster tidak otomatis berada di bawah lisensi tersebut. Teks ulasan asli tidak disertakan. URL dan nama penulis tetap dicatat di tabel ulasan.

Aplikasi menggunakan kartu film sebagai tampilan visual bawaan. URL poster pihak ketiga tetap tersedia pada data sumber, tetapi pemuatan poster online dinonaktifkan melalui konfigurasi kode sampai hak penggunaannya dipastikan.
""")
    st.markdown('[Halaman data](https://celluloidscore.com/about/data/) \u00b7 [Kebijakan editorial](https://celluloidscore.com/about/editorial-policy/) \u00b7 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)')
    st.caption('CineSensia \u2022 Python / Pandas / Streamlit / Plotly / TextBlob')

st.divider()
st.caption('CineSensia \u00b7 Discover Cinema. Understand Sentiment. | Data: Celluloid \u00b7 Snapshot 30 Nov 2026 | Sentimen: estimasi TextBlob, bukan opini audiens.')

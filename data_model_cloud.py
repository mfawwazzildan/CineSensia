"""Data operations shared by the CineSensia dashboard and checks."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
LABELS = ['Positive', 'Neutral', 'Negative']
COLORS = {'Positive': '#4dd8a6', 'Neutral': '#a6acc0', 'Negative': '#fa7885'}


def load_data():
    movies = pd.read_csv(DATA / 'movies.csv')
    reviews = pd.read_csv(DATA / 'reviews.csv')
    posters = pd.read_csv(DATA / 'poster_links.csv')

    if 'movie_id' in posters.columns:
        posters_dedup = posters.drop_duplicates('movie_id').copy()
        movies = movies.merge(posters_dedup, on='movie_id', how='left')

    if 'genre' in movies.columns:
        movies['genre_list'] = movies['genre'].fillna('').map(
            lambda x: [g.strip() for g in str(x).split(',') if g.strip()]
        )
    else:
        movies['genre_list'] = [[] for _ in range(len(movies))]

    if not reviews.empty and 'movie_id' in reviews.columns:
        agg = (
            reviews.groupby('movie_id', as_index=False)
            .agg(
                sentiment_score=('sentiment_score', 'mean'),
                review_count=('review_id', 'nunique'),
            )
        )
        agg = agg.drop_duplicates('movie_id')
        movies = movies.merge(agg, on='movie_id', how='left')
    else:
        movies['sentiment_score'] = pd.Series([float('nan')] * len(movies), dtype='float64')
        movies['review_count'] = 0

    movies['review_count'] = movies['review_count'].fillna(0).astype(int)
    movies['sentiment_label'] = movies['sentiment_score'].map(
        lambda x: 'No data' if pd.isna(x) else label(x)
    )
    return movies, reviews


def label(x, threshold=.05):
    return 'Positive' if x >= threshold else 'Negative' if x <= -threshold else 'Neutral'


def filter_movies(m, query='', years=None, genres=None, rated_only=False, min_score=0, sentiments=None):
    d = m.copy()
    if query and query.strip():
        q = query.strip().casefold()
        title_col = d['title'].fillna('').astype(str).str.casefold()
        dir_col = (
            d['director'].fillna('').astype(str).str.casefold()
            if 'director' in d.columns
            else pd.Series([''] * len(d), index=d.index)
        )
        mask = title_col.str.contains(q, regex=False) | dir_col.str.contains(q, regex=False)
        d = d[mask]
    if years:
        d = d[d['release_year'].between(*years)]
    if genres:
        g_set = set(genres)
        d = d[d['genre_list'].map(lambda g: bool(set(g) & g_set))]
    if rated_only or min_score > 0:
        d = d[d['celluloid_score'].ge(min_score)]
    if sentiments:
        d = d[d['sentiment_label'].isin(sentiments)]
    return d


def sort_movies(d, order):
    mapping = {
        'Rating tertinggi': (['celluloid_score', 'title', 'movie_id'], [False, True, True]),
        'Tahun terbaru': (['release_year', 'title', 'movie_id'], [False, True, True]),
        'Judul A\u2013Z': (['title', 'release_year', 'movie_id'], [True, True, True]),
        'Sentimen tertinggi': (['sentiment_score', 'title', 'movie_id'], [False, True, True]),
    }
    cols, asc = mapping.get(order, (['celluloid_score', 'title', 'movie_id'], [False, True, True]))
    valid_cols = [c for c in cols if c in d.columns]
    valid_asc = [a for c, a in zip(cols, asc) if c in d.columns]
    if not valid_cols:
        return d
    return d.sort_values(valid_cols, ascending=valid_asc, na_position='last')


def group_stats(m, field):
    d = m.copy()
    if field == 'genre':
        d = d.assign(genre=d['genre_list']).explode('genre')
    elif field == 'director' and 'director' in d.columns:
        d = d.assign(director=d['director'].fillna('').astype(str).str.split(' & ')).explode('director')
    d = d.dropna(subset=[field])
    d = d[d[field].astype(str).str.strip().ne('')].drop_duplicates(['movie_id', field])
    return (
        d.groupby(field, as_index=False)
        .agg(
            films=('movie_id', 'size'),
            rated=('celluloid_score', 'count'),
            mean_score=('celluloid_score', 'mean'),
        )
    )


def distribution(r):
    if r.empty or 'sentiment_label' not in r.columns:
        c = pd.Series([0] * len(LABELS), index=LABELS)
    else:
        c = r['sentiment_label'].value_counts().reindex(LABELS, fill_value=0)
    return pd.DataFrame({
        'sentiment': c.index,
        'count': c.values,
        'percentage': c.values * 100 / max(len(r), 1),
    })


def csv_bytes(df, columns):
    valid_cols = [col for col in columns if col in df.columns]
    return df[valid_cols].to_csv(index=False).encode('utf-8-sig')

"""Data operations shared by the CineSensia dashboard and checks."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
LABELS = ['Positive', 'Neutral', 'Negative']
COLORS = {'Positive':'#4dd8a6','Neutral':'#a6acc0','Negative':'#fa7885'}


def load_data():
    movies = pd.read_csv(DATA/'movies.csv')
    reviews = pd.read_csv(DATA/'reviews.csv')
    posters = pd.read_csv(DATA/'poster_links.csv')
    movies = movies.merge(posters,on='movie_id',how='left',validate='one_to_one')
    movies['genre_list'] = movies.genre.fillna('').map(lambda x: [g.strip() for g in x.split(',') if g.strip()])
    agg = reviews.groupby('movie_id').agg(sentiment_score=('sentiment_score','mean'), review_count=('review_id','nunique')).reset_index()
    movies = movies.merge(agg,on='movie_id',how='left',validate='one_to_one')
    movies['review_count'] = movies.review_count.fillna(0).astype(int)
    movies['sentiment_label'] = movies.sentiment_score.map(lambda x: 'No data' if pd.isna(x) else label(x))
    return movies,reviews


def label(x, threshold=.05):
    return 'Positive' if x >= threshold else 'Negative' if x <= -threshold else 'Neutral'


def filter_movies(m, query='', years=None, genres=None, rated_only=False, min_score=0, sentiments=None):
    d = m.copy()
    if query.strip():
        # literal search, not regex; handles punctuation in film titles
        q = query.strip().casefold()
        mask = d.title.fillna('').str.casefold().str.contains(q,regex=False) | d.director.fillna('').str.casefold().str.contains(q,regex=False)
        d = d[mask]
    if years: d = d[d.release_year.between(*years)]
    if genres: d = d[d.genre_list.map(lambda g: bool(set(g)&set(genres)))]
    if rated_only or min_score>0: d = d[d.celluloid_score.ge(min_score)]
    if sentiments: d = d[d.sentiment_label.isin(sentiments)]
    return d


def sort_movies(d, order):
    cols, asc = {'Rating tertinggi':(['celluloid_score','title','movie_id'],[False,True,True]),'Tahun terbaru':(['release_year','title','movie_id'],[False,True,True]),'Judul A–Z':(['title','release_year','movie_id'],[True,True,True]),'Sentimen tertinggi':(['sentiment_score','title','movie_id'],[False,True,True])}[order]
    return d.sort_values(cols,ascending=asc,na_position='last')


def group_stats(m, field):
    d = m.copy()
    if field=='genre': d = d.assign(genre=d.genre_list).explode('genre')
    elif field=='director': d = d.assign(director=d.director.str.split(' & ')).explode('director')
    d = d.dropna(subset=[field]).drop_duplicates(['movie_id',field])
    return d.groupby(field).agg(films=('movie_id','size'),rated=('celluloid_score','count'),mean_score=('celluloid_score','mean')).reset_index()


def distribution(r):
    c=r.sentiment_label.value_counts().reindex(LABELS,fill_value=0)
    return pd.DataFrame({'sentiment':c.index,'count':c.values,'percentage':c.values*100/max(len(r),1)})


def csv_bytes(df, columns):
    return df[columns].to_csv(index=False).encode('utf-8-sig')

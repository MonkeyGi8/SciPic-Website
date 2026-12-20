#!/usr/bin/env python3
"""Build approved SciPic website pages ONLY from public.website_scipics.

No privileged credentials, no private article or image storage access, no app DB writes.
Requires SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY environment variables.
Won't build previews from draft articles. Output to public_site/ subdirectory.
"""
import argparse
import html
import json
import os
from pathlib import Path
import re
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'public_site'
CANONICAL={
 'space-astronomy':'Space & Astronomy',
 'physics':'Physics',
 'biology':'Biology',
 'health-medicine':'Health & Medicine',
 'earth-climate':'Earth & Climate',
 'technology-ai':'Technology & AI',
 'archaeology-history':'Archaeology & History',
 'chemistry-materials':'Chemistry & Materials',
}

def published_rows():
    base=os.environ['SUPABASE_URL'].rstrip('/')
    key=os.environ['SUPABASE_PUBLISHABLE_KEY']
    if not base.startswith('https://'): raise ValueError('Expected HTTPS Supabase URL')
    r=requests.get(base+'/rest/v1/website_scipics', params={
       'select':'article_id,category_slug,category_name,title,short_summary,long_summary,why_it_matters,limits_uncertainties,confidence_explanation,confidence_level,image_alt_text,image_url,source_links,primary_research_url,first_published_in_app_at,published_at',
       'status':'eq.published', 'order':'published_at.desc', 'limit':'500'},
       headers={'apikey':key,'Authorization':'Bearer '+key}, timeout=45)
    r.raise_for_status()
    return r.json()

def check_rows(rows):
    ids=set()
    for r in rows:
       aid=r['article_id']
       if aid in ids:raise ValueError('Duplicate ID '+aid)
       ids.add(aid)
       if CANONICAL.get(r['category_slug'])!=r['category_name']:
           raise ValueError('Category mismatch '+aid)
       if not str(r.get('image_url') or '').startswith('https://'):
           raise ValueError('Missing valid public image URL '+aid)
       host=urlparse(r['image_url']).hostname
       if not host:raise ValueError('Invalid image URL host '+aid)
       for k in ('long_summary','why_it_matters','limits_uncertainties'):
           if not r.get(k):raise ValueError('Missing full editorial '+k+' '+aid)

def slug(s):
    import unicodedata
    a=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub('-+','-',re.sub('[^a-z0-9]+','-',a)).strip('-')[:85]

def new_tag(soup, tag, text=None, **attrs):
    x=soup.new_tag(tag,attrs=attrs)
    if text is not None:x.string=str(text)
    return x

def render_article(row, template):
    soup=BeautifulSoup(template,'html.parser')
    cat=row['category_name']; title=row['title']
    page=soup.select_one('main')
    if not page:raise ValueError('Missing main in story template')
    page.clear()
    head=new_tag(soup,'section',**{'class':'container article-hero'})
    head.append(new_tag(soup,'div',cat.upper(),**{'class':'eyebrow'}))
    head.append(new_tag(soup,'h1',title))
    when=(row.get('first_published_in_app_at') or '')[:10]
    head.append(new_tag(soup,'p',f"{when} · {(row.get('confidence_level') or 'Unrated').capitalize()} confidence",**{'class':'muted'}))
    page.append(head)
    art=new_tag(soup,'article',**{'class':'container article'})
    image=new_tag(soup,'img',alt=row.get('image_alt_text') or title,src=row['image_url'],**{'class':'article-visual'})
    art.append(image)
    art.append(new_tag(soup,'p','Original SciPic illustration. Native proportions; no website text overlays.',**{'class':'small-print'}))
    for label, key in [('The discovery','long_summary'),('Why it matters','why_it_matters'),('Limits & uncertainties','limits_uncertainties'),('Confidence & reliability','confidence_explanation')]:
       body=row.get(key) or ''
       if not body.strip():continue
       sec=new_tag(soup,'section',**{'class':'article-section'+(' limit' if key=='limits_uncertainties' else '')})
       sec.append(new_tag(soup,'h2',label))
       for para in re.split(r'\n\s*\n',body):
           if para.strip():sec.append(new_tag(soup,'p',para.strip()))
       art.append(sec)
    sec=new_tag(soup,'section',**{'class':'article-section'})
    sec.append(new_tag(soup,'h2','Sources & evidence'))
    sources=row.get('source_links') or []
    links=[]
    if row.get('primary_research_url'):links.append(('Primary research',row['primary_research_url']))
    for s in sources:
        url=s.get('url')
        if isinstance(url,str) and url.startswith('https://') and url not in [v[1] for v in links]:
            links.append((s.get('title') or s.get('name') or 'Source',url))
    for name,url in links:
        p=new_tag(soup,'p')
        a=new_tag(soup,'a',str(name)+' ↗',href=url,target='_blank',rel='noopener noreferrer')
        p.append(a);sec.append(p)
    art.append(sec)
    box=new_tag(soup,'div',**{'class':'strip'})
    copy=new_tag(soup,'div')
    copy.append(new_tag(soup,'h2','Explore more science in SciPic Premium.'))
    copy.append(new_tag(soup,'p','Up to 10 discoveries every day, one year of history, and unlimited saved SciPics.',**{'class':'muted'}))
    box.append(copy)
    box.append(new_tag(soup,'a','Discover Premium →',href='../premium/index.html',**{'class':'btn btn-primary'}))
    art.append(box);page.append(art)
    if soup.title:soup.title.string=title+' | SciPic'
    meta=soup.find('meta',attrs={'name':'description'})
    if meta:meta['content']=(row.get('short_summary') or '')[:155]
    return str(soup)

def build(rows):
    check_rows(rows)
    if not rows:raise ValueError('No approved public SciPics; nothing generated')
    import shutil
    OUTPUT.mkdir(exist_ok=True)
    for folder in ('assets',):
        dest=OUTPUT/folder
        if dest.exists():shutil.rmtree(dest)
        shutil.copytree(ROOT/folder,dest)
    shutil.copy2(ROOT/'index.html',OUTPUT/'index.html')
    shutil.copytree(ROOT/'premium',OUTPUT/'premium',dirs_exist_ok=True)
    d=BeautifulSoup((ROOT/'discover/index.html').read_text(encoding='utf-8'),'html.parser')
    grid=d.select_one('#storyGrid');grid.clear()
    cover=d.select_one('.story-feature .picture img')
    top=rows[0]
    if cover:
        cover['src']=top['image_url'];cover['alt']=top['title']
        for a in ('onerror','data-fallback'):cover.attrs.pop(a,None)
    info=d.select_one('.story-feature .info')
    if info:
        for selector,value in [('span.tag','FEATURED · '+top['category_name'].upper()),('h2',top['title']),('p.muted',top.get('short_summary') or '')]:
            t=info.select_one(selector)
            if t:t.string=value
        link=info.select_one('a')
        if link:link['href']='../stories/'+slug(top['title'])+'-'+top['article_id'][:8]+'.html'
    for warning in d.select('p.artwork-note'):
        warning.decompose()
    for row in rows:
        href='../stories/'+slug(row['title'])+'-'+row['article_id'][:8]+'.html'
        card=new_tag(d,'a',href=href,**{'class':'story-card','data-category':row['category_slug'],'data-search':(row['title']+' '+row['category_name']).lower()})
        cover=new_tag(d,'div',**{'class':'cover'})
        cover.append(new_tag(d,'img',src=row['image_url'],alt=row['title'],loading='lazy'))
        card.append(cover)
        info=new_tag(d,'div',**{'class':'info'})
        info.append(new_tag(d,'span',row['category_name'],**{'class':'tag'}))
        info.append(new_tag(d,'h3',row['title']))
        info.append(new_tag(d,'span',((row.get('first_published_in_app_at') or '')[:10]+' · '+(row.get('confidence_level') or 'Unknown').capitalize()+' confidence'),**{'class':'bottom'}))
        card.append(info);grid.append(card)
    count_label=d.select_one('.eyebrow[style]')
    if count_label:count_label.string=f'THE FEATURED COLLECTION · {len(rows)} SCIPICS · 8 CATEGORIES'
    intro=d.select_one('.page-head p.muted')
    if intro:intro.string=f'{len(rows)} handpicked discoveries across SciPic’s eight science categories. Explore original illustrations alongside complete scientific explanations and sources.'
    for p in d.select('p.small-print'):
        if 'Preview-only' in p.get_text():p.decompose()
    (OUTPUT/'discover').mkdir(exist_ok=True)
    (OUTPUT/'discover/index.html').write_text(str(d),encoding='utf-8')
    (OUTPUT/'stories').mkdir(exist_ok=True)
    template=next((ROOT/'stories').glob('*.html')).read_text(encoding='utf-8')
    for row in rows:
        path=OUTPUT/'stories'/(slug(row['title'])+'-'+row['article_id'][:8]+'.html')
        path.write_text(render_article(row,template),encoding='utf-8')
    (OUTPUT/'robots.txt').write_text('User-agent: *\nAllow: /\n',encoding='utf-8')
    print(f"Built {len(rows)} approved/public pages. Staged drafts were not queried or included.")

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true',help='Validate exact category filters and visual CSS without querying Supabase')
    args=ap.parse_args()
    if args.check:
        doc=BeautifulSoup((ROOT/'discover/index.html').read_text(encoding='utf-8'),'html.parser')
        buttons={b.get('data-slug'):b.get_text(strip=True) for b in doc.select('#filters button')}
        for slug,name in CANONICAL.items():
            assert buttons.get(slug)==name, (slug,buttons.get(slug),name)
        css=(ROOT/'assets/style.css').read_text()
        assert 'object-fit:contain' in css and 'height:auto' in css
        print('PASS: eight canonical category labels and image-preserving CSS.')
    else:build(published_rows())

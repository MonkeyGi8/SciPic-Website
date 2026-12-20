(()=>{'use strict';
const base='https://klgkbpwhmxzjjpjvdufx.supabase.co/functions/v1/scipic-website-public';
const article=document.querySelector('article.article');
const params=new URLSearchParams(location.search);
const id=article?.dataset.scipicId||params.get('id');
if(!id||!/^[0-9a-f-]{36}$/i.test(id))return;
const text=(el,value)=>{if(el)el.textContent=value||'';};
function pSection(id,content){const section=document.getElementById(id);if(!section)return;section.querySelectorAll('p').forEach(n=>n.remove());if(content)for(const chunk of content.split(/\n\s*\n/).filter(x=>x.trim())){const p=document.createElement('p');p.textContent=chunk;section.append(p)}else section.style.display='none'}
async function show(){try{
 const res=await fetch(base+'?id='+encodeURIComponent(id),{mode:'cors'});
 if(!res.ok)throw Error('Could not load article');const obj=await res.json();const a=obj.story;if(!a)throw Error('Article not found');
 document.title=a.title+' | SciPic Discover';
 text(document.querySelector('.article-hero h1'),a.title);
 text(document.querySelector('.article-hero .eyebrow'),a.category_name);
 text(document.querySelector('.article-hero .label-line'),(a.surfaced_at||a.first_published_in_app_at||'').slice(0,10)+' · '+(a.confidence_level||'')+' confidence');
 const img=document.querySelector('.article-visual');if(img){img.src=a.image_url;img.alt=a.image_alt_text||a.title}
 pSection('sectionDiscovery',a.long_summary);
 pSection('sectionWhy',a.why_it_matters);
 pSection('sectionLimits',a.limits_uncertainties);
 pSection('sectionConfidence',a.confidence_explanation);
 const sources=Array.isArray(a.source_links)?a.source_links.filter(s=>s&&s.url&&/^https:\/\//i.test(s.url)):[];
 const primary=sources.filter(s=>s.role==='primary');
 const primaryEl=document.getElementById('mainSource');if(primaryEl){primaryEl.textContent='Primary source: ';const list=(primary.length?primary:sources.slice(0,1));for(let i=0;i<list.length;i++){if(i)primaryEl.append(document.createTextNode(' · '));const aTag=document.createElement('a');aTag.textContent=list[i].name||list[i].title||'Original research';aTag.href=list[i].url;aTag.target='_blank';aTag.rel='noopener noreferrer';primaryEl.append(aTag)}}
 const section=document.getElementById('sectionSources');if(section){section.querySelectorAll('p,a,ul').forEach(n=>n.remove());const ul=document.createElement('ul');ul.className='source-list';for(const s of sources){const li=document.createElement('li'),name=document.createElement('a');name.href=s.url;name.target='_blank';name.rel='noopener noreferrer';name.className='source-name';name.textContent=s.name||'Research source';li.append(name);if(s.role){const kind=document.createElement('span');kind.className='source-kind';kind.textContent=s.role;li.append(kind)}if(s.title){const title=document.createElement('span');title.className='source-article';title.textContent=s.title;li.append(title)}ul.append(li)}section.append(ul)}
 }catch(error){console.warn('SciPic public article data not yet available:',String(error));if(!document.querySelector('.article-visual')?.getAttribute('src'))text(document.querySelector('.article-hero h1'),'This discovery is not available yet.')}}
show();
})();

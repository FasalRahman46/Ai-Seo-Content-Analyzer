"""Local Streamlit dashboard; saved HTML demo needs no network or key."""
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from src.scraper import parse_html, scrape, MAX_BYTES
from src.analyzer import SEOAnalyzer
from src.report import build_excel

load_dotenv()
BASE=Path(__file__).resolve().parent
st.set_page_config(page_title='AI SEO Content Analyzer',layout='wide')
st.title('AI SEO Content Analyzer')
st.caption('Fasal Rahman P | Local portfolio prototype · On-page audit, not a ranking forecast')
mode=st.sidebar.radio('Analysis engine',['offline','gemini'])
consent=st.sidebar.checkbox('Authorize sending extracted page text to Gemini') if mode=='gemini' else True
source=st.radio('Source',['Synthetic demo','Saved HTML','Public URL'],horizontal=True)
url='https://example.com/demo'; rival=''; uploaded=None
if source=='Public URL':
    st.info('Audit only public pages you have permission to access. Static HTML only; no JavaScript rendering.')
    url=st.text_input('Page URL'); rival=st.text_input('Competitor URL (optional)')
elif source=='Saved HTML': uploaded=st.file_uploader('Upload HTML',type=['html','htm'])
else: compare_demo=st.checkbox('Compare synthetic competitor',value=True)
if st.button('Analyse',type='primary',disabled=not consent):
    st.session_state.pop('audit',None)
    try:
        engine=SEOAnalyzer(mode=mode)
        if source=='Public URL': page=scrape(url); competitor=scrape(rival) if rival else None
        elif source=='Saved HTML':
            if not uploaded or uploaded.size>MAX_BYTES: raise ValueError('Choose an HTML file up to 2 MB.')
            page=parse_html(url,uploaded.getvalue().decode('utf-8',errors='replace')); competitor=None
        else:
            page=parse_html(url,(BASE/'assets/demo.html').read_text()); competitor=parse_html('https://example.org/demo',(BASE/'assets/competitor.html').read_text()) if compare_demo else None
        analysis=engine.analyse(page); comparison=engine.compare(page,competitor) if competitor else None
        st.session_state.audit=(page,analysis,comparison,mode)
    except ValueError as exc: st.error(str(exc))
    except Exception: st.error('Analysis failed. Check local configuration and input.')
if 'audit' in st.session_state:
    page,a,c,used=st.session_state.audit
    st.caption(f'Last completed analysis: {used} · {page.url.split("?",1)[0]}')
    x,y,z,w=st.columns(4); x.metric('On-page rubric',f'{a["seo_score"]}/100'); y.metric('Words',page.word_count); z.metric('Missing alt attributes',page.images_missing_alt); w.metric('Internal links',page.internal_links)
    st.text(a['summary'])
    t1,t2,t3,t4=st.tabs(['Keywords','Title & meta','Issues & fixes','Competitor'])
    with t1:
        st.text('Primary term: '+a['primary_keyword']); st.write('Suggested terms (not search volume):'); st.write(a['suggested_keywords']); st.write('Missing terms:'); st.write(a['missing_keywords'])
    with t2:
        st.text('Current title: '+page.title); st.text('Suggested: '+a['optimised_title']); st.text('Current meta: '+page.meta_description); st.text('Suggested: '+a['optimised_meta_description'])
    with t3:
        for k in ('heading_issues','content_issues','recommendations'): st.subheader(k.replace('_',' ').title()); st.write(a[k])
    with t4:
        if c:
            for k,v in c.items(): st.subheader(k.replace('_',' ').title()); st.write(v)
        else: st.info('Add a competitor URL or select the demo comparison.')
    st.download_button('Download Excel report',build_excel(page,a,c),'seo_report.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

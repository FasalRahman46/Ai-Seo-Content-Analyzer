import argparse,json
from pathlib import Path
from dotenv import load_dotenv
from src.scraper import scrape,parse_html,MAX_BYTES
from src.analyzer import SEOAnalyzer
from src.report import build_excel

def main():
    load_dotenv(); p=argparse.ArgumentParser(description='Local SEO audit'); source=p.add_mutually_exclusive_group(required=True); source.add_argument('url',nargs='?'); source.add_argument('--html',type=Path); source.add_argument('--demo',action='store_true'); p.add_argument('--competitor'); p.add_argument('--mode',choices=['offline','gemini'],default='offline'); p.add_argument('--allow-ai-transfer',action='store_true'); p.add_argument('--out',type=Path); a=p.parse_args()
    if a.mode=='gemini' and not a.allow_ai_transfer: p.error('Gemini needs --allow-ai-transfer consent.')
    try:
        if a.demo: a.html=Path(__file__).resolve().parent/'assets/demo.html'
        if a.html and a.html.stat().st_size>MAX_BYTES: raise ValueError('HTML exceeds 2 MB limit.')
        page=parse_html('https://example.com/demo',a.html.read_text(encoding='utf-8')) if a.html else scrape(a.url)
        engine=SEOAnalyzer(mode=a.mode); analysis=engine.analyse(page); comparison=engine.compare(page,scrape(a.competitor)) if a.competitor else None
        print(json.dumps({'mode':a.mode,'analysis':analysis,'comparison':comparison},indent=2))
        if a.out: a.out.write_bytes(build_excel(page,analysis,comparison))
    except (ValueError,OSError) as e: p.exit(1,f'Error: {e}\n')
if __name__=='__main__': main()

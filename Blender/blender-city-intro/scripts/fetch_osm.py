"""Fetch OpenStreetMap data for a bounding box through the Overpass API.

    python fetch_osm.py SOUTH WEST NORTH EAST OUT_DIR

Writes OUT_DIR/osm_areas.json (buildings and water, with geometry) and
OUT_DIR/osm_lines.json (roads, railways, waterways, parks). Standard library only.

The data is (c) OpenStreetMap contributors under the ODbL: credit them wherever the film
is shown, and say so in the project's sources file. Ask before downloading if the person
you are working for has not already agreed to it. The User-Agent below is deliberately
generic; do not put anyone's name or email in it.
"""
import json, sys, time, urllib.parse, urllib.request
from pathlib import Path

MIRRORS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
           'https://maps.mail.ru/osm/tools/overpass/api/interpreter']

def ask(query):
    data = urllib.parse.urlencode({'data': query}).encode()
    for attempt in range(6):
        for url in MIRRORS:
            try:
                req = urllib.request.Request(url, data=data, headers={'User-Agent': 'city-intro-research/1.0'})
                return json.load(urllib.request.urlopen(req, timeout=180))
            except Exception as error:                      # busy servers answer 429, 502 or 504: wait and move on
                print('  retry:', url.split('/')[2], type(error).__name__, file=sys.stderr)
                time.sleep(5+attempt*5)
    raise SystemExit('Overpass did not answer. Try again later.')

def main():
    if len(sys.argv) != 6:
        raise SystemExit(__doc__)
    s, w, n, e = map(float, sys.argv[1:5]); out = Path(sys.argv[5]); out.mkdir(parents=True, exist_ok=True)
    box = f'{s},{w},{n},{e}'
    areas = ask(f'[out:json][timeout:120];(way["building"]({box});way["natural"="water"]({box});relation["natural"="water"]({box}););out geom;')
    lines = ask(f'[out:json][timeout:120];(way["highway"]({box});way["railway"]({box});way["waterway"]({box});way["leisure"~"park|garden"]({box}););out geom;')
    (out/'osm_areas.json').write_text(json.dumps(areas), encoding='utf-8')
    (out/'osm_lines.json').write_text(json.dumps(lines), encoding='utf-8')
    tag = lambda el, k: (el.get('tags') or {}).get(k)
    print('buildings', sum(1 for el in areas['elements'] if tag(el, 'building')), 'water', sum(1 for el in areas['elements'] if tag(el, 'natural') == 'water'))
    print('roads', sum(1 for el in lines['elements'] if tag(el, 'highway')), 'rail', sum(1 for el in lines['elements'] if tag(el, 'railway')), 'waterways', sum(1 for el in lines['elements'] if tag(el, 'waterway')))

if __name__ == '__main__':
    main()

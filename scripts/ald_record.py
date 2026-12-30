"""Record each automatic translation deployment in Updates & Corrections."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import re

def record(text, today):
    day=today.isoformat()
    title=f'{today.day} {today.strftime("%B %Y")}'
    entry='<li>Updated the ALD automatic translation dictionaries and retry records; added language controls to newly published pages where necessary.</li>'
    marker=f'<time datetime="{day}">{title}</time></h2><ul>'
    if marker in text:
        return text.replace(marker,marker+entry,1)
    match=re.search(r'<section class="history-day">',text)
    if not match:
        raise ValueError('Updates & Corrections history not found')
    section=f'<section class="history-day"><h2>{marker}{entry}</ul></section>'
    return text[:match.start()]+section+text[match.start():]

if __name__=='__main__':
    p=Path('corrections/index.html')
    p.write_text(record(p.read_text(),datetime.now(ZoneInfo('America/Toronto')).date()))

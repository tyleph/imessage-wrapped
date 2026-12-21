from backend.app.importers import *
from backend.app.analytics import *
def e(value):
    return escape(str(value))

def stamp(m):
    return m.dt.strftime('%b %d · %I:%M %p')

def table(head,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join(f'<th>{e(h)}</th>' for h in head.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{e(x)}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def card(title,sub,body,opened=False):
    return f'<details {"open" if opened else ""}><summary>{e(title)} <small>{e(sub)}</small></summary>{body}</details>'

def tiles(pairs):
    return '<div class="tiles">'+''.join(f'<div><b>{e(x)}</b>{e(k)}</div>' for k,x in pairs)+'</div>'

def chips(counts,n=10):
    return ''.join(f'<span>{e(k)} <strong>{v:,}</strong></span>' for k,v in counts.most_common(n))

def replay(ms,name,idx):
    rate,minutes,clip=moment(ms)
    lines=[]
    for m in clip:
        side='mine' if m.who==ME else 'theirs'
        who='You' if m.who==ME else name
        lines.append(f'<div class="{side}"><small>{e(who)} · {m.dt:%H:%M:%S}</small><div>{e(m.text or "[Media or unavailable text]")}</div></div>')
    return f"""<details class="replay" id="clip{idx}"><summary>Replay {len(clip)} texts in {minutes} minutes
    <small>{stamp(clip[0])} · {rate:g} texts/min</small></summary>
    <p>Private conversation · media omitted</p>
    <button class="play">Play</button> <button class="all">Show all</button>
    <div class="thread">{''.join(lines)}</div></details>"""

def friend(ms,name,idx):
    starts,_,double,replies=stats(ms)
    other=[v for k,vs in replies.items() if k!=ME for v in vs]
    sent=sum(m.who==ME for m in ms)
    gap=max((b.t-a.t for a,b in zip(ms,ms[1:])),default=0)
    n=sum(starts.values())
    pairs=[('Sent / received',f'{sent:,} / {len(ms)-sent:,}'),('You started',f'{starts[ME]} of {n}' if n else '—'),
           ('Your reply',delay(replies[ME])),('Their reply',delay(other)),('Day streak',streak(ms)),
           ('Midnight–5 am',sum(m.dt.hour<5 for m in ms)),('Longest silence',duration(gap) if gap else '—'),
           ('Your follow-ups',double[ME])]
    return tiles(pairs)+replay(ms,name,idx)

def quote(m,labels,note):
    text=m.text or '［No text preview］'
    text=re.sub(r'https?://\S+|[\w.+-]+@[\w.-]+|(?:\+?\d[ .()-]*){7,}','[…]',text)
    return f'<blockquote>{e(text[:180])}{"…" if len(text)>180 else ""}</blockquote><small>{e(labels[m.who])} · {stamp(m)} · {e(note)}</small>'

def group(ms,labels,rx):
    total=Counter(m.who for m in ms)
    starts,ghosted,_,_=stats(ms)
    laugh=Counter()
    for m in ms:
        laugh[m.who]+=rx.get(m.guid,[]).count('laugh')
    roles=defaultdict(list)
    for counter,title in [(total,'Headliner'),(laugh,'Jester'),(starts,'Starter'),(ghosted,'Most ghosted')]:
        high=max(counter.values(),default=0)
        for k,v in counter.items():
            if high and v==high:
                roles[k].append(title)
    rows=[[labels[k],n,f'{n/len(ms):.0%}',laugh[k],starts[k],ghosted[k],' · '.join(roles[k]) or ''] for k,n in total.most_common()]
    html=table('Member|Texts|Share|Laughs|Starts|Ghosted|Awards',rows)
    top=sorted((m for m in ms if rx.get(m.guid)),key=lambda m:-len(rx[m.guid]))[:3]
    if top:
        html+=card('Most reacted to','Reveal excerpts',''.join(quote(m,labels,f'{len(rx[m.guid])} reactions') for m in top))
    picks=[]
    for i,m in enumerate(ms):
        if not m.text: continue
        neg=sum(r in ('dislike','question') for r in rx.get(m.guid,[]))
        if not neg: continue
        following=[]
        for j in range(i+1,len(ms)):
            b=ms[j]
            if b.t-m.t>600: break
            if b.who!=m.who: following.append(b.who)
        if len(set(following))>=2:
            picks.append((neg,len(following),i))
    if picks:
        html+=card('Did this start a debate?','Reveal candidates',''.join(quote(ms[i],labels,f'{neg} 👎 / ❓ · {n} follow-ups') for neg,n,i in sorted(picks,reverse=True)[:3]))
    return html

def language(mine):
    phrases,emoji=Counter(),Counter()
    for m in mine:
        text=re.sub(r'https?://\S+|\S+@\S+','',m.text.lower())
        emoji.update(EMOJI.findall(text))
        tokens=re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?",text)
        phrases.update(' '.join(p) for p in zip(tokens,tokens[1:],tokens[2:]))
    return '<h3>Emoji rotation</h3>'+chips(emoji)+'<h3>Three words at a time</h3>'+chips(phrases)

def heat(mine,dest):
    slots=defaultdict(Counter)
    for m in mine:
        slots[m.dt.weekday(),m.dt.hour][dest.get(m.guid,'Unassigned')]+=1
    peak=max(sum(c.values()) for c in slots.values())
    html='<div class="scroll"><div class="heat"><i></i>'+''.join(f'<i>{h:02}</i>' for h in range(24))
    for d in range(7):
        html+=f'<i>{day_abbr[d]}</i>'
        for h in range(24):
            c=slots[d,h]
            n=sum(c.values())
            info=f'{day_abbr[d]} {h:02}:00–{h:02}:59 · {n} sent'
            info+=''.join(f'\n{k} · {v}' for k,v in c.most_common(3))
            html+=f'<button title="{e(info)}" aria-label="{e(info)}" style="background:rgba(77,235,185,{.06+.94*n/peak:.3f})"></button>'
    return html+'</div></div><p>Tap a square for your top three chats across all matching weekdays this year.</p><output id="slot" aria-live="polite"></output>'

def report(year):
    labels,names,ms,d,g,rx=load(year)
    mine=[m for m in ms if m.who==ME]
    if not mine or not d: raise ValueError('Need sent messages and direct chats for this year')
    rank=sorted(d,key=lambda k:-len(d[k]))
    nd=sum(map(len,d.values()))
    ng=sum(map(len,g.values()))
    matched=sum(k.startswith('card') for k in d)
    top5=sum(len(d[k]) for k in rank[:5])
    days=Counter(m.dt.date() for m in mine)
    day,n=days.most_common(1)[0]
    hour,hits=Counter(m.dt.hour for m in mine).most_common(1)[0]
    doubles=sum(stats(v)[2][ME] for v in [*d.values(),*g.values()])
    quick=[x for v in d.values() for x in stats(v)[3][ME]]
    late=sum(m.dt.hour<5 for m in mine)
    title='Night owl' if late/len(mine)>.2 else 'Rapid responder' if quick and median(quick)<60 else 'Serial texter' if doubles/len(mine)>.33 else 'Inner circle' if top5/nd>.5 else 'Social butterfly'
    out=[Path(__file__).with_name('style.html').read_text().replace('YEAR',str(year))]
    add=out.append
    add(f'<header><small>PRIVATE EDITION　 /　 {year}　 •　 LOCAL ONLY</small><h1>Left on<br><em>Read.</em></h1><h3>{len(ms):,} messages exchanged</h3><p>{ms[0].dt:%b %d} – {ms[-1].dt:%b %d}　 /　 iMessage</p></header>')
    add('<nav><a href="#you">You</a><a href="#friends">Friends</a><a href="#months">Months</a><a href="#groups">Groups</a><a href="#notes">Notes</a></nav>')
    add(f'<section id="you"><small>01　 /　 YOUR TEXTING STYLE</small><h2>{title}</h2>')
    add(tiles([('Sent',f'{len(mine):,}'),('Received',f'{len(ms)-len(mine):,}'),('Median DM reply',delay(quick)),('After midnight · before 5',late),('Double texts',f'{doubles:,}'),('Days you sent a text',len(days))]))
    titles={k:names[k] or ' + '.join(labels[a] for a,_ in Counter(m.who for m in v if m.who!=ME).most_common(3)) or 'Untitled' for k,v in g.items()}
    dest={m.guid:'DM · '+labels[k] for k,v in d.items() for m in v if m.who==ME}
    for i,(k,v) in enumerate(sorted(g.items(),key=lambda pair:-len(pair[1])),1):
        for m in v:
            if m.who==ME:
                dest[m.guid]=f'Group {i} · {titles[k]}'
    daily=Counter(dest.get(m.guid,'Unassigned') for m in mine if m.dt.date()==day)
    add(f'<h3>{day:%B %d} was your busiest day.</h3><p>You sent {n:,} texts.</p>'+table('Chat|Sent',daily.most_common()))
    add(f'<h3>Your week by hour</h3><p>Your favorite hour was {hour:02}:00–{hour:02}:59 with {hits:,} sent.</p>'+heat(mine,dest)+language(mine)+'</section>')
    add(f'<section id="friends"><small>02　 /　 {nd:,} DIRECT MESSAGES</small><h2>Your inner circle</h2><p>Your top five accounted for {top5/nd:.1%} of your direct messages.</p>')
    peak,k=max((burst(d[k],5)[0],k) for k in rank[:20])
    add(f'<article>{e(labels[k])} and you exchanged <b>{peak} texts in 5 minutes.</b>{stamp(burst(d[k],5)[1])} · <a href="#clip{rank.index(k)+1}">Replay conversation</a></article>')
    for i,k in enumerate(rank[:20],1):
        add(card(f'{i:02}　{labels[k]}',f'{len(d[k]):,} texts',friend(d[k],labels[k],i),i<=5))
    add('</section><section id="months"><small>03　 /　 THE MONTHLY CHARTS</small><h2>Who held #1?</h2>')
    rows=[]
    for mo in range(1,13):
        mc=Counter({k:sum(m.dt.month==mo for m in v) for k,v in d.items()})
        total=sum(m.dt.month==mo for m in ms)
        rows.append([month_abbr[mo],f'{total:,}']+[f'{labels[k]} · {n:,}' if n else '—' for k,n in mc.most_common(5)])
    add(table('Month|All texts|#1|#2|#3|#4|#5',rows)+'</section>')
    add(f'<section id="groups"><small>04　 /　 {ng:,} GROUP MESSAGES</small><h2>The group chats</h2><p>Top 20 of {len(g)} active threads. Open a group for its awards. Excerpts are private and may contain sensitive details.</p>')
    for i,k in enumerate(sorted(g,key=lambda k:-len(g[k]))[:20],1):
        name=titles[k]
        add(card(f'{i:02}　{name}',f'{len(g[k]):,} texts',group(g[k],labels,rx),i==1))
    add(f'''</section><section id="notes"><small>05　 /　 HOW TO READ THIS</small><h2>Counting notes</h2>
    <p>Generated {datetime.now():%b %d, %Y} from local iMessage history in Mac local time. Includes media rows, excludes reactions and system events from volume. {len(ms)-nd-ng} unassigned messages count only in overall statistics. Sync gaps can affect results.</p>
    <p>{matched} of {len(d)} direct identities matched Contacts. A shared card merges addresses. Ten-digit local numbers assume +1. Guest labels mean no unique match. Group titles fall back to active members. Only people who posted appear.</p>
    <p>After six hours of silence, the next author earns a start. Most ghosted counts messages containing a question mark immediately before such gaps. It cannot tell whether anyone deliberately ignored a question. Reply times measure speaker changes within six hours. A double text is each consecutive message you send within that gap. Streaks count days either person texted. Peak moments maximize combined texts per minute across rolling 5, 10, 30 and 60 minute windows. Ties favor more texts. Playback is accelerated.</p>
    <p>Headliner leads volume, Jester leads laugh additions. Ties share awards. Reactions count additions this year, including later removals. Debate picks require 👎 or ❓ and two other speakers within ten minutes. Activity alone cannot establish disagreement.</p>
    <p>Style picks the first match in order — over 20% overnight, median reply under a minute, over one-third follow-ups, majority of DMs in the top five, otherwise social butterfly. Phrases use your sent texts only. Emoji detection is approximate.</p>
    <p>This offline file contains names, full peak conversations and excerpts even when collapsed. Keep it private.</p></section></main></html>''')
    print(len(ms),len(mine),matched,len(d),len(g),top5,nd,ng,title,delay(quick),doubles,day,n,hour,hits,late)
    import hashlib, base64
    script=Path(__file__).with_name('interaction.js').read_text()
    digest=base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    out[0]=out[0].replace("default-src 'none';",f"default-src 'none'; script-src 'sha256-{digest}';")
    out[-1]=out[-1].replace('</main>',f'</main><script>{script}</script>')
    return ''.join(out)

if __name__=='__main__':
    os.umask(0o077)
    year=int(sys.argv[1]) if len(sys.argv)>1 else datetime.now().year
    folder=Path(__file__).parent/'private'
    folder.mkdir(exist_ok=True,mode=0o700)
    (folder/f'wrapped-{year}.html').write_text(report(year))

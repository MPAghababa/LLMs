"""Generate the README illustration from the example market and break-even rule."""
from .policy import hurdle


def cover(rate):
    result = hurdle(rate, 20, 125)
    if result["required"] > 30:
        raise ValueError("Example must fit in the illustrated month.")
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 564" width="1200" height="564" role="img" aria-labelledby="title description">
<title id="title">Night Shift · New York City pricing example</title>
<desc id="description">Thirty windows on each floor represent nights. Twenty booked nights at 160 dollars and sixteen at 200 dollars both earn 3,200 dollars.</desc>
<defs>
<linearGradient id="sky" x2="0%" y2="100%"><stop stop-color="#141630"/><stop offset=".65" stop-color="#51437c"/><stop offset="1" stop-color="#c2858f"/></linearGradient>
<linearGradient id="gold" x2="0%" y2="100%"><stop stop-color="#ffe8a0"/><stop offset="1" stop-color="#ffad4c"/></linearGradient>
<pattern id="grid" width="18" height="21" patternUnits="userSpaceOnUse"><rect x="4" y="5" width="5" height="7" fill="#79759a" opacity=".34"/></pattern>
</defs>
<rect width="1200" height="564" fill="url(#sky)"/>
<circle cx="1025" cy="106" r="80" fill="#ffde9a" opacity=".05"/>
<circle cx="1025" cy="106" r="61" fill="#ffde9a" opacity=".09"/>
<circle cx="1025" cy="106" r="44" fill="#ffe7a8"/>''']
    def rect(x,y,w,h,c):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
    def text(x,y,s,size,color="#fffaeb",align="start",bold="bold",family="Arial,sans-serif",extra=""):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" font-family="{family}" font-weight="{bold}" fill="{color}" {extra}>{s}</text>')
    for i in range(39):
        x,y=(i*179)%1190, 8+(i*83)%170
        if x>705 or y<27:
            rect(x,y,2,2,"#e7dcf5")
    for i in range(16):
        x=i*77
        y=195-(i*43%33) if x<700 else 165-(i*37%62)
        if i==13: y=172
        rect(x,y,78,225-y,"#242140")
        rect(x,y,78,225-y,"url(#grid)")
        if i in (10,12,14):
            rect(x+14,y-14,47,14,"#242140")
            rect(x+28,y-32,18,19,"#242140")
            rect(x+36,y-58,2,28,"#242140")
            rect(x+35,y-60,4,3,"#ff9976")
    text(52,51,"N I G H T   S H I F T     /     N Y C",18,"#ffca73")
    text(48,123,"Four nights to spare",70,"#fff4d9",family="Georgia,serif",extra='letter-spacing="-2"')
    text(53,160,"How many nights can you lose and still earn the same amount?",23,bold="normal")
    rect(0,224,1200,340,"#171932")
    rect(0,219,1200,6,"#8378a3")
    rect(0,226,1200,3,"#0c1026")
    text(50,268,"RATE  ×  NIGHTS",16,"#bcbbd9")
    text(320,268,"30 NIGHTS    /    ONE WINDOW PER NIGHT",16,"#bcbbd9")
    text(1150,268,"GROSS",16,"#bcbbd9","end")
    for i,(p,n) in enumerate([(rate,20),(result["price"],result["required"])]):
        y=293+i*105
        text(50,y+41,f"${p/100:g} × {n}",38)
        text(51,y+68,["BASELINE","PROPOSAL"][i],15,"#ffcc80")
        for j in range(30):
            x=320+j*21
            rect(x-2,y-2,19,65,"#0c1026")
            rect(x,y,15,60,"url(#gold)" if j<n else "#3e4367")
            rect(x,y+10,15,3,"#1b1e39")
            rect(x+7,y+13,1,47,"#683c38" if j<n else "#1b1e39")
            rect(x-2,y+60,19,3,"#686481")
        text(1150,y+45,f"${p*n/100:,.0f}",38,"#ffe29c","end")
        rect(48,y+84,1104,1,"#474665")
    text(50,532,"Illustrative occupancy   /   Entire home or apartment   /   Historical listing median",18,"#d1cfe1",bold="normal")
    text(1150,532,"MP Aghababa, PhD",18,"#d1cfe1","end")
    return "".join(parts)+"</svg>"

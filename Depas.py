import urllib.request
import re
from datetime import datetime

# ============================================
# CONFIGURATION
# ============================================
M3U_URL = "https://raw.githubusercontent.com/buhtigd1/STV8/refs/heads/main/stv8.m3u"

TODAY = datetime.now().strftime("%d-%m-%Y")
OUTPUT_FILE = f"gracias.m3u"

# Tournament mapping
TOURNAMENT_MAP = {
    "Liga Portugal": "Liga Portugal",
    "LaLiga": "LaLiga",
    "Premier League": "Premier League",
    "Championship": "Championship",
    "Serie A": "Serie A",
    "Bundesliga": "Bundesliga",
    "Ligue 1": "Ligue 1",
    "FA Cup": "FA Cup",
    "INDIAN SUPER LEAGUE": "Indian Super League",
    "INTERNATIONAL LEAGUE T20": "International League T20",
    "WOMENS BIG BASH LEAGUE": "Womens Big Bash League",
    "Mens CWC Qualifiers": "ICC Mens CWC Qualifiers",
    "Champions League": "UEFA Champions League",
    "Europa League": "UEFA Europa League",
    "World Cup": "FIFA World Cup",
    "NBA": "NBA",
    "Formula 1": "Formula 1",
    "Cricket": "Cricket",
}


def fetch_m3u(url):
    """URL se M3U content fetch karta hai."""
    print(f"📥 Fetching: {url}")
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/149.0.0.0 Safari/537.36"
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8", errors="ignore")


def get_tournament_name(extinf_line):
    """
    EXTINF line se tournament ka naam nikalta hai.
    Pehle TOURNAMENT_MAP mein dhundta hai, phir fallback.
    """
    # group-title ki value nikalo
    group_match = re.search(r'group-title="([^"]*)"', extinf_line)
    if not group_match:
        return "Uncategorized"

    group = group_match.group(1)

    # 1. TOURNAMENT_MAP mein dhundho (case-insensitive)
    for keyword, new_name in TOURNAMENT_MAP.items():
        if keyword.lower() in group.lower():
            return new_name

    # 2. Fallback: comma ke baad ka text lo, time hata kar
    # Example: ",10:15 - 16:29 - Mens CWC Qualifiers Playoff: ITA vs NAM - English"
    # Target: "Mens CWC Qualifiers Playoff"
    comma_match = re.search(r',\s*(.+)$', extinf_line)
    if not comma_match:
        return "Uncategorized"

    title_part = comma_match.group(1).strip()

    # Time pattern hatao: "10:15 - 16:29 - " ya "10:15 - "
    title_part = re.sub(r'^\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}\s*-\s*', '', title_part)
    title_part = re.sub(r'^\d{1,2}:\d{2}\s*-\s*', '', title_part)

    # Ab title_part kuch aisa hai: "Mens CWC Qualifiers Playoff: ITA vs NAM - English"
    # Isme se sirf tournament ka naam chahiye (colon se pehle ka part)
    # Aur " - " ke baad ka server part hata do
    
    # Pehle " - " ke baad ka hatao (server names)
    # Lekin dhyan rahe ki "Mens CWC Qualifiers Playoff: ITA vs NAM" mein " - " nahi hai
    # Toh sirf last " - XXX" hatao
    title_part = re.sub(r'\s+-\s+[^-]+$', '', title_part)

    # Ab agar colon hai to colon se pehle ka lo
    if ':' in title_part:
        title_part = title_part.split(':')[0].strip()

    # Agar " vs " hai to usse pehle ka lo (match naam hata do)
    if ' vs ' in title_part:
        title_part = title_part.split(' vs ')[0].strip()

    # Clean up
    title_part = title_part.strip()

    if title_part:
        return title_part

    return "Uncategorized"


def replace_group_title(extinf_line, new_group):
    """EXTINF line mein group-title replace karta hai."""
    return re.sub(
        r'group-title="[^"]*"',
        f'group-title="{new_group}"',
        extinf_line
    )


def process_m3u(content, today_date):
    """M3U content ko process karke filtered output return karta hai."""
    lines = content.splitlines()
    output = ['#EXTM3U url-tvg=""']
    current_block = []
    keep_block = False
    total_channels = 0
    kept_channels = 0

    for line in lines:
        if line.startswith("#EXTINF"):
            if keep_block and current_block:
                output.extend(current_block)
                kept_channels += 1

            current_block = []
            keep_block = False

            date_match = re.search(
                r'group-title="(\d{2}-\d{2}-\d{4})"', line
            )

            if date_match and date_match.group(1) == today_date:
                keep_block = True
                total_channels += 1
                tournament = get_tournament_name(line)
                new_line = replace_group_title(line, tournament)
                current_block.append(new_line)
            elif date_match and date_match.group(1) != today_date:
                total_channels += 1

        elif keep_block:
            current_block.append(line)

    if keep_block and current_block:
        output.extend(current_block)
        kept_channels += 1

    return "\n".join(output), total_channels, kept_channels


def main():
    print("=" * 50)
    print("🎬 M3U Filter & Group Converter")
    print("=" * 50)
    print(f"📅 Today's Date: {TODAY}")
    print()

    try:
        content = fetch_m3u(M3U_URL)
        print(f"✅ Fetched {len(content)} characters")
    except Exception as e:
        print(f"❌ Fetch error: {e}")
        return

    print("⚙️  Processing channels...")
    result, total, kept = process_m3u(content, TODAY)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(result)

    print()
    print("=" * 50)
    print(f"✅ Done! Output file: {OUTPUT_FILE}")
    print(f"📊 Total channels found: {total}")
    print(f"📺 Channels for today: {kept}")
    print(f"📁 File size: {len(result)} characters")
    print("=" * 50)


if __name__ == "__main__":
    main()

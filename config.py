"""Settings you can tune without touching the logic.

Fantasy points (FP) use your league's own scoring, because ESPN computes
the averages and projections with Boom Shakalaka's settings.
"""

LEAGUE_ID = 41791233
SEASON = 2027          # ESPN names the 2026-27 season "2027"
MY_TEAM_NAME = "King Coopa"
LEAGUE_URL = f"https://fantasy.espn.com/basketball/league?leagueId={LEAGUE_ID}"
ADD_PLAYERS_URL = f"https://fantasy.espn.com/basketball/players/add?leagueId={LEAGUE_ID}"

# --- How a player's expected FP per game is computed ---------------------------
# Until this date: blend of ESPN projection, season average and last 15 days.
# From this date on: real points only — season average and last-15-day
# average, with more weight on the last 15 days. Projection only for players
# with no games at all (e.g. back from a long injury).
PROJECTIONS_UNTIL = "2026-11-02"
LAST15_WEIGHT = 0.65        # season average gets the rest (0.35)

# --- Who counts as a "good player" whose absence matters -------------------
# A player whose value (FP per game) is at or above this triggers an injury
# alert even when he isn't on your team, as long as a free teammate benefits.
STAR_MIN_FP = 30.0

# --- Replacement suggestions ----------------------------------------------
# A free agent must be worth at least this to be suggested as a pickup.
BENEFICIARY_MIN_FP = 15.0
# How many free agents to pull from ESPN each run (sorted by % owned).
FREE_AGENT_POOL = 250
# How many replacement names to show per alert.
MAX_SUGGESTIONS = 2

# Only alert on other teams' injuries when the best free replacement, *with
# the extra minutes he should get*, beats your worst player minus this margin.
ACTIONABLE_ONLY = True
ACTIONABLE_MARGIN_FP = 0.0

# --- Who absorbs the minutes of an absent player ------------------------------
# Share of the freed minutes by position distance (PG=1 ... C=5), so a PG out
# mostly helps guards, but teams also slide players over (SF->SG, PF->SF, new
# PF in), so farther positions still get a little.
POS_WEIGHTS = [1.0, 0.6, 0.25, 0.1, 0.05]   # distance 0, 1, 2, 3, 4
MAX_MPG = 36                                # nobody goes above this
DEFAULT_MPG = 20                            # when ESPN has no minutes yet
DEFAULT_OUT_MPG = 30                        # minutes freed by a starter

# Absences at least this long get the "replacement is worth it for weeks" flag.
LONG_ABSENCE_DAYS = 14

# --- Hot free agents ---------------------------------------------------------
# A "good game" is at least this many fantasy points.
HOT_GAME_FP = 30.0
# Individual 🔥 alert: moving average of the last HOT_AVG_GAMES games reaches
# HOT_GAME_FP (needs at least HOT_MIN_GAMES games). Fires when it crosses.
HOT_AVG_GAMES = 3
HOT_MIN_GAMES = 2
# Single big games don't get their own alert; they go in the hourly digest.
HOT_SINGLE_GAME_FP = None
# Hourly digest: every free agent who finished a game with HOT_GAME_FP or more.
DIGEST_EVERY_MINUTES = 60
# Only games that started at least this many hours ago count (finished).
HOT_GAME_DONE_HOURS = 3
# Ignore streaks whose last game is older than this.
HOT_FRESH_HOURS = 36
# Check per-game stats at most every N minutes (it's a heavier request).
HOT_CHECK_MINUTES = 15

# --- Week planning (streaming, lineup, matchup) ---------------------------------
MATCHUP_ADD_LIMIT = 10      # league rule: 10 acquisitions per matchup
KEEP_FP = 30.0              # never plan to drop players averaging this or more
MAX_STREAM_SLOTS = 2        # how many weak roster spots to rotate at most
ADD_COST_FP = 3.0           # an add must earn at least this (adds are scarce)
MIN_STREAM_GAIN_FP = 8.0    # don't suggest a plan that gains less than this
STREAM_CANDIDATES = 40      # best healthy FAs considered for the plan
MIN_STREAMER_FP = 18.0      # don't burn an add on anyone below this
PLAN_HOUR_ET = 10           # weekly plan / daily step reminder after this hour
LINEUP_CHECK_MIN_BEFORE = (90, 20)   # window before the day's first tip-off
WAIVER_HOURS = 26           # recently dropped players are on waivers this long

# --- Extra alerts -----------------------------------------------------------------
RETURN_MIN_FP = 25.0        # returning free agent must be worth at least this
COLD_AVG_GAMES = 3          # your player's moving average window
COLD_RATIO = 0.7            # alert when that average falls below 70% of his season average
COLD_MIN_BASE_FP = 20.0     # ignore low-value players
COLD_MIN_DROP = 5           # minutes drop (vs his average) worth flagging
TRADE_DEADLINE = "2027-01-25"
SELL_HIGH_RATIO = 1.15      # last 15 days >= 115% of season average
SELL_HIGH_MIN_DIFF = 4.0
BUY_LOW_MIN_FP = 30.0       # only target good players
BUY_LOW_RATIO = 0.85        # last 15 days <= 85% of season average
PLAYOFF_TEAMS = 8
LAST_DAY_CLOSE_RATIO = 0.08 # "close" = projected gap within 8% on the last day
LOPSIDED_RATIO = 1.25       # league trade flagged when one side gets 25%+ more value

# --- Drop alerts ------------------------------------------------------------
# Alert when a dropped player's value beats your worst rostered player
# (IR slot excluded) by at least this margin.
DROP_MARGIN_FP = 0.0

# --- NBA trades / team changes -------------------------------------------------
# Only alert on team changes for players at or above this value, or anyone
# on your roster.
TRADE_MIN_FP = 18.0

# --- Statuses that mean "won't play" -------------------------------------
OUT_STATUSES = {"OUT", "INJURY_RESERVE", "SUSPENSION"}

STATUS_LABELS = {
    "ACTIVE": "Ativo",
    "DAY_TO_DAY": "Day-to-day",
    "QUESTIONABLE": "Questionable",
    "PROBABLE": "Probable",
    "DOUBTFUL": "Doubtful",
    "GAME_TIME_DECISION": "Game-time decision",
    "OUT": "OUT",
    "INJURY_RESERVE": "OUT (longo prazo)",
    "SUSPENSION": "Suspenso",
}

# --- Error alerts ----------------------------------------------------------
# If ESPN fails (e.g. cookies expired), warn at most once per this many hours.
ERROR_ALERT_HOURS = 6
# Network errors (ESPN down, connection reset) only alert after this long.
ESPN_DOWN_ALERT_MINUTES = 30

# Real-NBA trades to watch: if the key player changes NBA team, the trade
# alert lists who should gain a role (owner, season avg, last 15) plus a note.
TRADE_WATCH = {
    "Anthony Davis": [("Alex Sarr", "vira o pivô titular (se o Embiid NÃO vier no lugar)"),
                      ("Kyshawn George", "mais arremessos"), ("AJ Dybantsa", "mais arremessos")],
    "Joel Embiid": [("Dominick Barlow", "minutos de pivô no PHI"), ("Adem Bona", "minutos de pivô no PHI"),
                    ("Alex Sarr", "⚠️ se Embiid for para o WAS, Sarr volta a ser reserva")],
    "Domantas Sabonis": [("Maxime Raynaud", "provável pivô titular"), ("Precious Achiuwa", "minutos de garrafão")],
    "Zach LaVine": [("Keegan Murray", "mais arremessos"), ("Emanuel Sharp", "minutos no perímetro")],
    "Aaron Gordon": [("Max Strus", "titular no LAC com a saída de Rui/DJJ/Dunn"), ("Keaton Wagler", "mais minutos no LAC"),
                     ("Trevon Brazile", "⚠️ perde minutos no DEN se Rui/DJJ chegarem")],
    "Rui Hachimura": [("Brandon Ingram", "mais arremessos"), ("Max Strus", "titular"), ("Darius Garland", "mais uso")],
    "Derrick Jones Jr.": [("Max Strus", "minutos de ala"), ("Kobe Sanders", "minutos no perímetro")],
    "Jamal Murray": [("Ryan Nembhard", "armador"), ("Christian Braun", "mais bola"), ("Nikola Jokic", "mais assistências")],
    "Draymond Green": [("Gui Santos", "minutos de ala-pivô"), ("Yaxel Lendeborg", "mais minutos")],
    "Kristaps Porzingis": [("Gui Santos", "minutos no garrafão")],
    "Yves Missi": [("Derik Queen", "minutos de pivô reserva")],
    "Zion Williamson": [("Derik Queen", "vira titular"), ("Jeremiah Fears", "mais uso"), ("Michael Porter Jr.", "mais uso")],
    "Herbert Jones": [("Saddiq Bey", "mais minutos"), ("Trendon Watford", "minutos de ala")],
    "Lauri Markkanen": [("Ace Bailey", "mais arremessos"), ("Brice Sensabaugh", "mais minutos"),
                        ("Jaren Jackson Jr.", "mais minutos de ala-pivô")],
    "Kyrie Irving": [("Cooper Flagg", "ainda mais bola"), ("Walter Clayton Jr.", "armador")],
    "Miles McBride": [("Tyler Kolek", "armador reserva")],
    "Kawhi Leonard": [("Collin Murray-Boyles", "mais minutos"), ("Ja'Kobe Walter", "mais minutos")],
    "Dejounte Murray": [("Collin Gillespie", "armador titular")],
    "Jalen Smith": [("Nic Claxton", "vira o pivô titular"), ("Patrick Williams", "minutos de ala-pivô")],
    "Brook Lopez": [("Isaiah Jackson", "vira o pivô titular")],
    "Kris Dunn": [("Keaton Wagler", "minutos de armador"), ("Kobe Sanders", "minutos no perímetro")],
    "Jusuf Nurkic": [("Jaxson Hayes", "vira o pivô titular"), ("Jaren Jackson Jr.", "minutos de pivô"), ("Mo Bamba", "pivô reserva")],
    "Day'Ron Sharpe": [("Danny Wolf", "vira o pivô titular")],
    "Isaiah Hartenstein": [("Aday Mara", "vira o pivô titular"), ("Jaylin Williams", "pivô reserva")],
    "Naz Reid": [("Moussa Diabate", "mais minutos"), ("Ryan Kalkbrenner", "pivô reserva")],
    "Daniel Gafford": [("Morez Johnson Jr.", "minutos de pivô")],
    "John Collins": [("Ronald Holland II", "minutos de ala-pivô")],
    "Walker Kessler": [("Sandro Mamukelashvili", "vira o pivô titular")],
    "Tyler Herro": [("Ryan Rollins", "vira o armador principal"), ("Brayden Burries", "mais arremessos"), ("AJ Green", "minutos no perímetro")],
    "Norman Powell": [("Jordan Hawkins", "minutos de ala-armador"), ("Buddy Hield", "minutos de ala-armador"), ("Isaac Okoro", "titular")],
    "Jordan Poole": [("Egor Demin", "minutos de armador"), ("Mikel Brown Jr.", "mais bola")],
    "Josh Giddey": [("Tre Jones", "vira o armador titular")],
    "Trae Young": [("Bub Carrington", "armador"), ("Tre Johnson", "mais arremessos"), ("Kyshawn George", "mais bola")],
    "Andrew Nembhard": [("Braden Smith", "armador reserva"), ("Tyrese Haliburton", "mais uso")],
    "Kelly Oubre Jr.": [("Johnny Furphy", "minutos de ala")],
    "Ty Jerome": [("Cam Spencer", "segue titular"), ("Javon Small", "minutos de armador")],
    "Scoot Henderson": [("Sidy Cissoko", "mais minutos"), ("Chris Youngblood", "minutos de armador")],
    "Marcus Smart": [("Reed Sheppard", "mais minutos")],
}

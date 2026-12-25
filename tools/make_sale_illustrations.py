#!/usr/bin/env python3
"""The Science of the Sale illustrations (Dec 24, 2026): one lead drawing per part, ten in all.
Same rules as make_money_traps_illustrations.py: 360-unit viewBox, text 12.5 units and up, every color from the
.illo classes in assets/site.css (nothing here sets a color), identity always paired with a second cue.
Every document, name and number drawn here is made up and each drawing says so.
Run by hand: python3 tools/make_sale_illustrations.py [out dir]  (default articles/illustrations)."""
import html, os, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join("articles", "illustrations")
os.makedirs(OUT, exist_ok=True)
W = 360


def esc(s):
    return html.escape(str(s), quote=True)


def T(x, y, s, cls="", anchor="start"):
    a = "" if anchor == "start" else f' text-anchor="{anchor}"'
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x:g}" y="{y:g}"{a}{c}>{esc(s)}</text>'


def R(x, y, w, h, cls, rx=0):
    r = f' rx="{rx:g}"' if rx else ""
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"{r} class="{cls}"/>'


def L(x1, y1, x2, y2, cls):
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" class="{cls}"/>'


def P(d, cls):
    return f'<path d="{d}" class="{cls}"/>'


def C(cx, cy, r, cls):
    return f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" class="{cls}"/>'


def tag(x, y, w, h, label):
    """An inverted label: ink box, sheet-colored text."""
    return R(x, y, w, h, "ink-fill", rx=3) + T(x + w / 2, y + h / 2 + 4.5, label, "xs rev", "middle")


def fictional(y):
    return T(W, y, "FICTIONAL · FOR ILLUSTRATION", "cap", "end")


def row(b, y, left, right, cls="s"):
    b.append(T(12, y, left, cls))
    b.append(T(W - 12, y, right, cls, "end"))


def down_arrow(b, x, y, h=16):
    b.append(L(x, y, x, y + h - 5, "ink-line"))
    b.append(P(f"M{x - 5:g},{y + h - 7:g} L{x:g},{y + h:g} L{x + 5:g},{y + h - 7:g}", "ink-line"))


def write(name, h, body, title, desc):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h:g}" role="img" '
           f'aria-labelledby="{name}-t {name}-d">'
           f'<title id="{name}-t">{esc(title)}</title><desc id="{name}-d">{esc(desc)}</desc>\n'
           + "\n".join(body) + "\n</svg>\n")
    with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote", name, h)


# ---------------------------------------------------------------- 1. A Dollar Down
def installment_contract():
    b = []
    b.append(T(0, 16, "The payment leads; the total is left to you", "h"))
    b.append(T(0, 36, "A made-up contract of the 1920s kind", "s i2"))
    y = 52
    b.append(R(0.5, y + 0.5, W - 1, 172, "sheet", rx=6))
    b.append(tag(12, y + 12, 150, 22, "EASY PAYMENT PLAN"))
    b.append(T(12, y + 66, "$1 down", "big"))
    b.append(T(12, y + 92, "$1 a week", "big"))
    b.append(T(W - 12, y + 66, "Sewing machine", "s i2", "end"))
    b.append(L(12, y + 106, W - 12, y + 106, "rule"))
    row(b, y + 126, "Cash price", "$50.00")
    row(b, y + 146, "Weekly payments", "54")
    row(b, y + 166, "Total of all payments", "not printed", "s i2")
    y += 188
    b.append(R(0.5, y + 0.5, W - 1, 70, "well", rx=6))
    b.append(T(12, y + 22, "WORKED OUT BY THE BUYER", "cap"))
    row(b, y + 42, "$1 down + 54 weeks at $1", "$55.00", "s b")
    row(b, y + 61, "More than the cash price", "$5.00")
    b.append(fictional(y + 90))
    write("sale-installment-contract", y + 98, b,
          "An installment contract leads with the payment and leaves the total to the buyer",
          "A made-up contract of the 1920s kind for a sewing machine. In the largest type: $1 down, $1 a week. "
          "In small type: cash price $50.00, 54 weekly payments. The total of all payments is not printed. "
          "Worked out by the buyer: $1 down plus 54 weeks at $1 is $55.00, which is $5.00 more than the cash "
          "price. Fictional, for illustration.")


# ---------------------------------------------------------------- 2. Green Stamps
def stamp_book():
    b = []
    b.append(T(0, 16, "A book half full", "h"))
    b.append(T(0, 36, "Each square stands for 40 stamps of a 1,200-stamp book", "s i2"))
    y = 52
    b.append(R(0.5, y + 0.5, W - 1, 224, "sheet", rx=6))
    b.append(tag(12, y + 12, 110, 22, "SAVER BOOK"))
    b.append(T(W - 12, y + 28, "Page 1 of 1", "xs i2", "end"))
    cols, rows_, filled = 6, 5, 17
    sw, sh, gap = 48, 26, 8
    x0, y0 = 12 + (W - 24 - (cols * sw + (cols - 1) * gap)) / 2, y + 48
    n = 0
    for r in range(rows_):
        for c in range(cols):
            x, yy = x0 + c * (sw + gap), y0 + r * (sh + gap)
            if n < filled:
                b.append(R(x, yy, sw, sh, "teal-fill", rx=2))
            else:
                b.append(R(x + 0.5, yy + 0.5, sw - 1, sh - 1, "well", rx=2))
            n += 1
    y += 240
    row(b, y + 8, "Pasted in (the filled squares)", "680 stamps", "s b")
    row(b, y + 28, "Still to go", "520 stamps")
    b.append(L(0, y + 40, W, y + 40, "rule"))
    row(b, y + 60, "What 680 stamps buy today", "nothing")
    row(b, y + 80, "What a full book buys", "one catalog item")
    b.append(fictional(y + 104))
    write("sale-stamp-book", y + 112, b,
          "A half-full stamp book is worth nothing until it is finished",
          "A made-up saver book of 30 squares, each standing for 40 stamps of a 1,200-stamp book. Seventeen "
          "squares are filled, 680 stamps; thirteen are empty, 520 stamps still to go. What 680 "
          "stamps buy today: nothing. What a full book buys: one item from the catalog. Fictional, for "
          "illustration.")


# ---------------------------------------------------------------- 3. The List Knows You
def list_to_cluster():
    b = []
    b.append(T(0, 16, "From a name to a type", "h"))
    b.append(T(0, 36, "What the seller's card said about one made-up household", "s i2"))
    y = 52
    stages = [
        ("1890s · THE LIST", ["M. Example", "Rural Route 2, Anytown"],
         "A name and where to send the catalog"),
        ("1960s · THE ZIP CODE", ["M. Example", "12 Sample Road, Anytown 00000"],
         "Five digits to sort the mail, and the list"),
        ("1970s · THE CLUSTER", ["M. Example · 00000", "Cluster 14: “Maple and Minivans”"],
         "What neighbors like these tend to buy"),
    ]
    for i, (head, lines, note) in enumerate(stages):
        b.append(R(0.5, y + 0.5, W - 1, 98, "sheet", rx=6))
        b.append(tag(12, y + 12, 172, 22, head))
        b.append(T(12, y + 54, lines[0], "m"))
        b.append(T(12, y + 73, lines[1], "s"))
        b.append(T(12, y + 91, note, "xs i2"))
        y += 98
        if i < 2:
            down_arrow(b, W / 2, y + 4, 16)
            y += 24
    b.append(fictional(y + 22))
    write("sale-list-to-cluster", y + 30, b,
          "A mailing-list card went from a name, to a zip code, to a cluster",
          "Three made-up cards for the same household. 1890s, the list: M. Example, Rural Route 2, Anytown; a "
          "name and where to send the catalog. 1960s, the zip code: M. Example, 12 Sample Road, Anytown 00000; "
          "five digits to sort the mail, and the list. 1970s, the cluster: M. Example, 00000, Cluster 14, "
          "Maple and Minivans; what neighbors like these tend to buy. Fictional, for illustration.")


# ---------------------------------------------------------------- 4. The Ask at the Register
def register_receipt():
    b = []
    b.append(T(0, 16, "What was compared, and what was added", "h"))
    b.append(T(0, 36, "A made-up receipt from an electronics counter", "s i2"))
    y = 52
    b.append(R(0.5, y + 0.5, W - 1, 214, "sheet", rx=6))
    b.append(tag(12, y + 12, 86, 22, "RECEIPT"))
    row(b, y + 60, "Television", "$499.00", "m")
    b.append(T(12, y + 78, "The price the buyer shopped around for", "xs i2"))
    b.append(L(12, y + 92, W - 12, y + 92, "rule dashed"))
    b.append(T(12, y + 112, "OFFERED AFTER THE YES", "cap"))
    row(b, y + 134, "3-year protection plan", "$89.99")
    row(b, y + 154, "Premium cable", "$34.99")
    row(b, y + 174, "Setup service", "$49.99")
    b.append(L(12, y + 186, W - 12, y + 186, "rule"))
    row(b, y + 205, "Total", "$673.97", "s b")
    y += 230
    b.append(R(0.5, y + 0.5, W - 1, 52, "well", rx=6))
    row(b, y + 22, "Added at the register", "$174.97", "s b")
    b.append(T(12, y + 41, "35% on top of the price that was compared", "xs i2"))
    b.append(fictional(y + 72))
    write("sale-register-receipt", y + 80, b,
          "On this receipt the add-ons offered after the sale add 35% to the price",
          "A made-up receipt. Television, $499.00: the price the buyer shopped around for. Offered after the "
          "yes: 3-year protection plan $89.99, premium cable $34.99, setup service $49.99. Total $673.97. "
          "Added at the register: $174.97, which is 35% on top of the price that was compared. Fictional, "
          "for illustration.")


# ---------------------------------------------------------------- 5. The Resort Fee
def price_tag():
    b = []
    b.append(T(0, 16, "One room, two numbers", "h"))
    b.append(T(0, 36, "A made-up hotel price, as advertised and as paid", "s i2"))
    y = 52
    b.append(R(0.5, y + 0.5, W - 1, 92, "sheet", rx=6))
    b.append(tag(12, y + 12, 132, 22, "SEARCH RESULTS"))
    b.append(T(12, y + 66, "$89", "big"))
    b.append(T(68, y + 66, "a night", "s"))
    b.append(T(12, y + 84, "The number that ranks the hotel in a search", "xs i2"))
    y += 100
    down_arrow(b, W / 2, y, 16)
    y += 24
    b.append(R(0.5, y + 0.5, W - 1, 150, "sheet", rx=6))
    b.append(tag(12, y + 12, 96, 22, "CHECKOUT"))
    row(b, y + 58, "Room", "$89.00")
    row(b, y + 78, "Resort fee (mandatory)", "$35.00")
    row(b, y + 98, "Taxes, 13% of both", "$16.12")
    b.append(L(12, y + 110, W - 12, y + 110, "rule"))
    row(b, y + 130, "Total for one night", "$140.12", "s b")
    y += 162
    b.append(R(0.5, y + 0.5, W - 1, 34, "well", rx=6))
    b.append(T(12, y + 22, "57% more than the number that was advertised", "s"))
    b.append(fictional(y + 54))
    write("sale-price-tag", y + 62, b,
          "A room advertised at $89 a night costs $140.12 with its mandatory fee and taxes",
          "A made-up hotel price. In the search results: $89 a night, the number that ranks the hotel in a "
          "search. At checkout: room $89.00, mandatory resort fee $35.00, taxes at 13% of both $16.12, total "
          "for one night $140.12. That is 57% more than the number that was advertised. Fictional, for "
          "illustration.")


# ---------------------------------------------------------------- 6. Until You Cancel
def two_paths():
    b = []
    b.append(T(0, 16, "One step in, six steps out", "h"))
    b.append(T(0, 36, "A made-up subscription, joining and leaving", "s i2"))
    y = 52
    b.append(R(0.5, y + 0.5, W - 1, 72, "sheet", rx=6))
    b.append(tag(12, y + 12, 76, 22, "TO JOIN"))
    b.append(C(24, y + 54, 10, "teal-fill"))
    b.append(T(24, y + 58.5, "1", "xs rev", "middle"))
    b.append(T(44, y + 58.5, "Tap “Start free trial”", "s"))
    y += 84
    steps = ["Find “Manage account” in settings", "Read “Call us to cancel”",
             "Call during business hours", "Wait on hold",
             "Decline the first offer, then the second", "Ask for a confirmation number"]
    h = 46 + len(steps) * 30
    b.append(R(0.5, y + 0.5, W - 1, h, "sheet", rx=6))
    b.append(tag(12, y + 12, 86, 22, "TO LEAVE"))
    yy = y + 56
    b.append(L(24, yy, 24, yy + (len(steps) - 1) * 30, "lead"))
    for i, s in enumerate(steps):
        b.append(C(24, yy, 10, "ink-fill"))
        b.append(T(24, yy + 4.5, str(i + 1), "xs rev", "middle"))
        b.append(T(44, yy + 4.5, s, "s"))
        yy += 30
    y += h
    b.append(fictional(y + 22))
    write("sale-two-paths", y + 30, b,
          "Joining this subscription takes one step and leaving it takes six",
          "A made-up subscription. To join, one step: tap Start free trial. To leave, six steps: find Manage "
          "account in settings; read Call us to cancel; call during business hours; wait on hold; decline the "
          "first offer, then the second; ask for a confirmation number. Fictional, for illustration.")


# ---------------------------------------------------------------- 7. The Default Option
def tip_screen():
    b = []
    b.append(T(0, 16, "The choice made before you chose", "h"))
    b.append(T(0, 36, "A made-up checkout screen", "s i2"))
    y = 52
    b.append(R(0.5, y + 0.5, W - 1, 232, "sheet", rx=14))
    row(b, y + 34, "Coffee", "$4.50", "m")
    b.append(L(12, y + 48, W - 12, y + 48, "rule"))
    b.append(T(W / 2, y + 76, "Add a tip?", "h", "middle"))
    bw, gap = 100, 12
    x0 = (W - (3 * bw + 2 * gap)) / 2
    opts = [("20%", "$0.90", False), ("25%", "$1.13", True), ("30%", "$1.35", False)]
    for i, (pct, amt, on) in enumerate(opts):
        x = x0 + i * (bw + gap)
        if on:
            b.append(R(x, y + 92, bw, 70, "ink-fill", rx=8))
            b.append(T(x + bw / 2, y + 124, pct, "big rev", "middle"))
            b.append(T(x + bw / 2, y + 148, amt, "s rev", "middle"))
        else:
            b.append(R(x + 0.5, y + 92.5, bw - 1, 69, "well", rx=8))
            b.append(T(x + bw / 2, y + 124, pct, "big", "middle"))
            b.append(T(x + bw / 2, y + 148, amt, "s", "middle"))
    b.append(T(x0 + bw + gap + bw / 2, y + 182, "▲ already marked", "xs b", "middle"))
    b.append(T(W / 2 - 50, y + 214, "Custom", "xs i2", "middle"))
    b.append(T(W / 2 + 50, y + 214, "No tip", "xs i2", "middle"))
    y += 244
    b.append(R(0.5, y + 0.5, W - 1, 52, "well", rx=6))
    b.append(T(12, y + 22, "The marked button is the seller's choice.", "s"))
    b.append(T(12, y + 41, "The two ways out are in the smallest type.", "s"))
    b.append(fictional(y + 72))
    write("sale-tip-screen", y + 80, b,
          "A checkout screen with the middle tip already marked and the exits in small type",
          "A made-up checkout screen for a $4.50 coffee. Add a tip? Three buttons: 20%, $0.90; 25%, $1.13, "
          "already marked; 30%, $1.35. Below them in the smallest type: Custom, and No tip. The marked button "
          "is the seller's choice. The two ways out are in the smallest type. Fictional, for illustration.")


# ---------------------------------------------------------------- 8. Free to Play
def gem_store():
    b = []
    b.append(T(0, 16, "Two price lists that never line up", "h"))
    b.append(T(0, 36, "A made-up in-game store", "s i2"))
    y = 52
    b.append(R(0.5, y + 0.5, W - 1, 92, "sheet", rx=6))
    b.append(tag(12, y + 12, 176, 22, "DOLLARS BUY GEMS"))
    row(b, y + 58, "Pack of 500 gems", "$4.99")
    row(b, y + 78, "Pack of 1,200 gems", "$9.99")
    y += 100
    down_arrow(b, W / 2, y, 16)
    y += 24
    b.append(R(0.5, y + 0.5, W - 1, 92, "sheet", rx=6))
    b.append(tag(12, y + 12, 164, 22, "GEMS BUY ITEMS"))
    row(b, y + 58, "Costume", "800 gems")
    row(b, y + 78, "Skip a 4-hour wait", "150 gems")
    y += 104
    b.append(R(0.5, y + 0.5, W - 1, 90, "well", rx=6))
    b.append(T(12, y + 22, "TO BUY THE COSTUME", "cap"))
    row(b, y + 42, "Smallest pack that covers 800 gems", "$9.99", "s b")
    row(b, y + 61, "Gems left over", "400")
    b.append(T(12, y + 80, "Not enough for a second costume", "xs i2"))
    b.append(fictional(y + 110))
    write("sale-gem-store", y + 118, b,
          "In this game store an 800-gem costume takes a $9.99 pack and leaves 400 gems over",
          "A made-up in-game store. Dollars buy gems: a pack of 500 gems for $4.99, a pack of 1,200 gems for "
          "$9.99. Gems buy items: a costume for 800 gems, skipping a 4-hour wait for 150 gems. To buy the "
          "costume, the smallest pack that covers 800 gems costs $9.99, and 400 gems are left over, not "
          "enough for a second costume. Fictional, for illustration.")


# ---------------------------------------------------------------- 9. The Price That Moves
def seat_prices():
    b = []
    b.append(T(0, 16, "One seat, three prices", "h"))
    b.append(T(0, 36, "Seat 14C on one made-up flight, by when the buyer looked", "s i2"))
    y = 56
    rows_ = [("Six weeks before", 129, "teal-fill"), ("One week before", 219, "teal-fill"),
             ("The day before", 389, "teal-fill")]
    top = 389
    for i, (when, price, fill) in enumerate(rows_):
        b.append(T(0, y + 12, when, "s m"))
        b.append(T(W, y + 12, f"${price}", "s b", "end"))
        b.append(R(0, y + 22, W, 16, "well", rx=3))
        b.append(R(0, y + 22, W * price / top, 16, fill, rx=3))
        y += 56
        if i < 2:
            b.append(L(0, y - 8, W, y - 8, "rule"))
    b.append(R(0.5, y + 0.5, W - 1, 52, "well", rx=6))
    b.append(T(12, y + 22, "Same seat, same flight, same airline.", "s"))
    b.append(T(12, y + 41, "The day-before price is three times the first.", "s"))
    b.append(fictional(y + 72))
    write("sale-seat-prices", y + 80, b,
          "The same seat on the same flight costs $129, $219 or $389 depending on the day",
          "Seat 14C on one made-up flight, priced at three moments. Six weeks before: $129. One week before: "
          "$219. The day before: $389. Same seat, same flight, same airline. The day-before price is three "
          "times the first. Fictional, for illustration.")


# ---------------------------------------------------------------- 10. The Price That Knows You
def two_phones():
    b = []
    b.append(T(0, 16, "The price you weren't shown", "h"))
    b.append(T(0, 36, "One made-up item, on two buyers' phones", "s i2"))
    y = 52
    pw, ph, gap = 168, 214, 24
    for i, (who, price) in enumerate([("BUYER A", "$84.00"), ("BUYER B", "$97.00")]):
        x = i * (pw + gap)
        b.append(R(x + 0.5, y + 0.5, pw - 1, ph - 1, "sheet", rx=16))
        b.append(R(x + pw / 2 - 20, y + 10, 40, 5, "range-fill", rx=2.5))
        b.append(R(x + 14, y + 30, pw - 28, 74, "well", rx=6))
        b.append(T(x + pw / 2, y + 72, "Running shoes", "s i2", "middle"))
        b.append(T(x + pw / 2, y + 138, price, "big", "middle"))
        b.append(R(x + 24, y + 156, pw - 48, 30, "ink-fill", rx=6))
        b.append(T(x + pw / 2, y + 176, "Buy now", "s rev", "middle"))
        b.append(tag(x + pw / 2 - 40, y + ph + 10, 80, 22, who))
    y += ph + 44
    b.append(R(0.5, y + 0.5, W - 1, 52, "well", rx=6))
    b.append(T(12, y + 22, "Same item, same store, same minute.", "s"))
    b.append(T(12, y + 41, "Neither buyer can see the other screen.", "s"))
    b.append(fictional(y + 72))
    write("sale-two-phones", y + 80, b,
          "Two buyers see different prices for the same item and neither can see the other's",
          "One made-up item on two buyers' phones at the same store in the same minute. Buyer A's screen: "
          "running shoes, $84.00. Buyer B's screen: running shoes, $97.00. Neither buyer can see the other "
          "screen. Fictional, for illustration.")


if __name__ == "__main__":
    installment_contract()
    stamp_book()
    list_to_cluster()
    register_receipt()
    price_tag()
    two_paths()
    tip_screen()
    gem_store()
    seat_prices()
    two_phones()

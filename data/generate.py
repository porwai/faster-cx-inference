"""Generate the synthetic support workload. Deterministic: same seed, same bytes. No real people or companies.

Each conversation is a full scripted transcript. Every assistant message carries `expect`: either the one
correct tool call or null (a plain reply is correct). Requests are teacher-forced: the server always sees
the scripted history, so stock and tuned get byte-identical prompts at every step.
"""
import json, pathlib, random, sys

HERE = pathlib.Path(__file__).parent
SEED = 20261228


def fn(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": required, "additionalProperties": False}}}


S = lambda d: {"type": "string", "description": d}
E = lambda d, *v: {"type": "string", "enum": list(v), "description": d}
TOOLS = [
    fn("lookup_customer", "Find a customer record by email address.", {"email": S("Email address exactly as the customer wrote it, in lower case.")}, ["email"]),
    fn("list_orders", "List the recent orders of a customer, newest first, with items, prices and tracking numbers.",
       {"customer_id": S("Customer id from the customer record, for example cus_ab12cd."),
        "status": E("Only return orders with this status. Leave out for all orders.", "processing", "shipped", "delivered", "cancelled")}, ["customer_id"]),
    fn("track_shipment", "Get the live carrier status and expected delivery date of a parcel.", {"tracking_number": S("Carrier tracking number from the order.")}, ["tracking_number"]),
    fn("create_return", "Start a return for one item and email the return label to the customer.",
       {"order_id": S("Order number, for example TP-123456."), "sku": S("SKU of the item to return."),
        "reason": E("Reason code.", "changed_mind", "wrong_size", "not_as_described", "arrived_late")}, ["order_id", "sku", "reason"]),
    fn("issue_refund", "Refund an item to the original payment method without a return.",
       {"order_id": S("Order number, for example TP-123456."), "sku": S("SKU of the item to refund."),
        "amount_cents": {"type": "integer", "description": "Amount in cents.", "minimum": 1},
        "reason": E("Reason code.", "damaged", "defective", "missing_item")}, ["order_id", "sku", "amount_cents", "reason"]),
    fn("update_shipping_address", "Change the delivery address of an order that is still processing.",
       {"order_id": S("Order number."), "line1": S("Street and number, with flat or unit if given."), "city": S("City."),
        "region": S("State, province or county."), "postal_code": S("Postal code."), "country": S("Two-letter ISO country code.")},
       ["order_id", "line1", "city", "region", "postal_code", "country"]),
    fn("cancel_order", "Cancel an order that is still processing.", {"order_id": S("Order number.")}, ["order_id"]),
    fn("update_subscription", "Pause, resume or cancel a Pantry Box subscription.",
       {"subscription_id": S("Subscription id from the customer record."), "action": E("What to do.", "pause", "resume", "cancel")}, ["subscription_id", "action"]),
    fn("search_help_center", "Search product guides for assembly, cleaning and usage instructions.", {"query": S("Short search phrase.")}, ["query"]),
    fn("escalate_to_human", "Hand the conversation to a person.",
       {"team": E("Team.", "safety", "legal", "billing", "logistics", "support_lead"), "priority": E("Priority.", "normal", "high", "urgent"),
        "summary": S("One or two sentences for the next person.")}, ["team", "priority", "summary"]),
]

FIRST = "Amara Bilal Carmen Dmitri Elif Farah Goran Hana Ilse Jorge Kavya Linnea Mateo Nadia Oskar Priya Quentin Rosa Samir Tove Umar Vera Wendell Ximena Yusuf Zofia Anselm Beatrix Corin Delphine".split()
LAST = "Achterberg Bellweather Castellanos Dunmore Eriksdottir Fairweather Galbraith Hollis Ibarra Jankowski Kessler Lindqvist Moreau Nakagawa Okonkwo Petrakis Quill Rosenthal Sandoval Thackeray Ueda Vantongeren Whitlock Yarrow Zielinski".split()
PRODUCTS = [  # name, sku prefix, price in cents
    ("walnut serving tray", "TRY-WAL", 4800), ("linen throw in oat", "THR-LIN", 5800), ("stoneware dinner set", "DIN-STO", 12900),
    ("cast iron skillet", "SKL-CAS", 6450), ("electric gooseneck kettle", "KTL-GSN", 8900), ("burr coffee grinder", "GRD-BUR", 11500),
    ("oak side table", "TBL-OAK", 14900), ("ceramic table lamp", "LMP-CER", 7250), ("wool runner rug", "RUG-WOL", 13800),
    ("glass storage jars, set of 6", "JAR-GLS", 3950), ("copper measuring cups", "CUP-COP", 2875), ("beech cutting board", "BRD-BEE", 3600),
    ("milk frother", "FRT-MLK", 4425), ("folding step stool", "STL-FLD", 5200), ("enamel stock pot", "POT-ENA", 7700),
    ("cotton bath towels, set of 4", "TWL-COT", 6100), ("rattan laundry basket", "BSK-RAT", 6875), ("digital kitchen scale", "SCL-DIG", 3325),
    ("velvet cushion in moss", "CSH-VEL", 3150), ("hand blender", "BLD-HND", 5995), ("wall clock in ash", "CLK-ASH", 4650), ("salad spinner", "SPN-SLD", 2790),
]
COLORS = ["NAT", "BLK", "GRN", "SND", "BLU", "WHT", "RST"]
ADDR = [("14 Alder Court", "Portland", "OR", "97205", "US", "the US"), ("902 Pinecrest Avenue, Unit 5", "Madison", "WI", "53703", "US", "United States"),
        ("77 Harbour Lane", "Halifax", "NS", "B3H 2Y9", "CA", "Canada"), ("3 Millbrook Terrace", "Leeds", "West Yorkshire", "LS6 2AB", "GB", "United Kingdom"),
        ("21 Quay Street, Flat 2", "Galway", "County Galway", "H91 X2TR", "IE", "Ireland"), ("Lindenweg 48", "Freiburg", "Baden-Württemberg", "79098", "DE", "Germany"),
        ("560 Cottonwood Drive", "Boise", "ID", "83702", "US", "USA"), ("18 Banksia Road", "Fremantle", "WA", "6160", "AU", "Australia"),
        ("2210 Juniper Street, Apt 3B", "Asheville", "NC", "28801", "US", "the United States"), ("Prinsengracht 402", "Amsterdam", "Noord-Holland", "1016 JC", "NL", "the Netherlands")]
CARRIERS = ["Northline", "ParcelJet", "BlueFinch Freight"]
CITIES = ["Columbus, OH", "Memphis, TN", "Reno, NV", "Allentown, PA", "Joliet, IL"]
usd = lambda c: f"${c / 100:,.2f}"

POLICY = [
    (["Quick question, how long does standard shipping normally take and what does it cost?", "What are your standard delivery times, and is there a charge?", "How many days is regular shipping, and do I ever get it free?"],
     ["Standard shipping takes 3 to 5 business days and costs $6.95. It is free for orders over $75.00.", "Regular delivery is 3 to 5 business days. It costs $6.95, or nothing if your order is over $75.00."]),
    (["Do my gift cards run out at some point?", "I still have an old gift card in a drawer. Does it expire?", "Is there an expiry date on your gift cards?"],
     ["Gift cards never expire, so you can use yours whenever you like. They cover products and shipping, but not the Pantry Box.", "No, they do not expire. You can spend them on products and shipping, though not on the Pantry Box."]),
    (["When exactly do you charge my card, when I order or later?", "I see a pending charge already. Do you take the money before it ships?", "At what point is my card actually charged?"],
     ["We charge your card when the order ships, not when you place it. A pending authorisation before that is normal.", "The charge goes through when the order ships. What you see before that is only an authorisation, and it is nothing to worry about."]),
    (["If something I bought goes on sale next week, can I get the difference back?", "Do you do price matching if the price drops after I order?", "What happens if an item gets cheaper right after I bought it?"],
     ["If the price drops within 14 days of your order, we refund the difference once. Clearance items are the exception.", "Yes, once per item and within 14 days of the order. Clearance items are not included."]),
    (["Can I use two promo codes on the same order?", "Is it possible to stack discount codes?", "I have two codes from your newsletter. Can I combine them?"],
     ["Only one promo code can be used per order, and it has to be entered before the order is placed.", "Sorry, it is one code per order. A code also cannot be added once the order is placed, so pick the better one at checkout."]),
    (["What kind of warranty do the kitchen appliances have?", "How long are your small appliances under warranty?", "Is there a guarantee on things like kettles and grinders?"],
     ["All small appliances have a 2-year warranty.", "Our small appliances are covered by a 2-year warranty."]),
    (["Would I have to pay customs if I send something to a friend in Germany?", "Do you ship to Ireland, and are there import fees on delivery?", "My sister lives in France. Can you ship there, and would she pay duties?"],
     ["Yes, we ship there. It takes 7 to 12 business days, and duties are already included in the checkout price, so nothing is due on delivery.", "We do ship there, usually in 7 to 12 business days. Import duties are part of the checkout price, so there is nothing to pay at the door."]),
    (["Can I pay with crypto by any chance?", "Which payment methods do you take?", "Do you accept PayPal or Apple Pay?"],
     ["We accept Visa, Mastercard, American Express, PayPal and Apple Pay. We do not take cryptocurrency, cheques or cash on delivery.", "You can pay with Visa, Mastercard, American Express, PayPal or Apple Pay."]),
    (["How fast is express, and is it free on big orders?", "What does express shipping cost?", "If I need something quickly, what are my options?"],
     ["Express shipping takes 1 to 2 business days and costs $18.50. There is no free express option, even on larger orders.", "Express is $18.50 and arrives in 1 to 2 business days. The free shipping offer covers standard delivery only."]),
]
HELP = [
    (["How do I season the cast iron skillet before first use?", "The skillet is sticking badly. How should I season it?"], "Seasoning cast iron", "Wash with hot water and dry fully. Rub a thin layer of flaxseed or rapeseed oil over every surface. Bake upside down at 230 C (450 F) for 1 hour and let it cool in the oven. Repeat three times.", "Wash and dry it, rub on a very thin layer of oil, then bake it upside down at 230 C (450 F) for an hour and let it cool in the oven. Three rounds give the best result."),
    (["Is there a trick to descaling the gooseneck kettle?", "My gooseneck kettle has white flakes inside. How do I clean it?"], "Descaling kettles", "Fill to half with equal parts water and white vinegar. Bring to the boil, switch off and leave for 30 minutes. Empty, then boil fresh water twice. Repeat every 6 weeks in hard-water areas.", "Fill it halfway with equal parts water and white vinegar, bring it to the boil and leave it for 30 minutes. Empty it and boil fresh water twice before you use it again."),
    (["Can the wool runner go in the washing machine?", "Someone spilled wine on the wool runner. How do I clean it?"], "Caring for wool rugs", "Do not machine wash. Blot spills at once with a dry cloth. Dab with cold water and a wool detergent, working from the edge to the centre. Dry flat, away from heat.", "Please keep it out of the washing machine. Blot the spot, dab it with cold water and a little wool detergent from the edge inwards, and let it dry flat away from heat."),
    (["I can't work out how to put the oak side table together. Any instructions?", "Which screws go where on the oak side table?"], "Assembling the oak side table", "Attach the four legs with the 60 mm bolts, finger tight. Fix the lower shelf with the 35 mm screws. Turn upright on a level floor, then tighten all bolts with the supplied hex key.", "Attach the legs with the 60 mm bolts, finger tight, then fix the lower shelf with the 35 mm screws. Stand the table on a level floor and tighten everything with the hex key."),
    (["How do I set the grind size on the burr grinder for French press?", "What grinder setting should I use for espresso?"], "Burr grinder settings", "Settings run from 1 (finest) to 30. Espresso 4 to 7, moka pot 8 to 11, filter 14 to 18, French press 24 to 28. Change the setting only while the grinder is running.", "Use 24 to 28 for French press, 14 to 18 for filter and 4 to 7 for espresso. Change the setting only while the grinder is running."),
    (["What's the right way to oil the beech cutting board?", "My cutting board looks dry and pale. What should I do?"], "Caring for wooden boards", "Hand wash only and dry upright. Once a month, apply food-safe mineral oil with a cloth, leave overnight and wipe off the rest. Do not use olive oil, because it turns rancid.", "Wipe food-safe mineral oil over it, leave it overnight and wipe off what is left. Once a month is enough. Avoid olive oil, because it turns rancid."),
]
CLOSE = (["That's everything, thanks for your help!", "Great, that sorts me out. Thank you!", "Perfect, nothing else from me. Have a good evening.", "Thanks a lot, you've been really helpful. Bye!"],
         ["You're welcome. Have a lovely day, and write to us any time.", "Happy to help. Enjoy the rest of your day.", "Glad that is sorted. Take care."])


def tool_msgs(cid, name, args, result):
    return [{"role": "assistant", "content": "", "tool_calls": [{"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]},
            {"role": "tool", "tool_call_id": cid, "content": json.dumps(result, ensure_ascii=False)}]


def build(i, rng):
    first, last = rng.choice(FIRST), rng.choice(LAST)
    email = f"{first}.{last}{rng.randint(1, 99)}@example.{rng.choice(['com', 'org', 'net'])}".lower()
    cus = "cus_" + "".join(rng.choices("abcdefghjkmnpqrstuvwxyz23456789", k=8))
    sub = "sub_" + "".join(rng.choices("abcdefghjkmnpqrstuvwxyz23456789", k=8))
    sub_state = rng.choice(["active", "active", "paused"])
    addr = rng.choice(ADDR)
    prods = rng.sample(PRODUCTS, 8)

    def item(p, q=1):
        return {"sku": f"{p[1]}-{rng.choice(COLORS)}-{rng.randint(10, 99)}", "name": p[0], "quantity": q, "unit_price_cents": p[2]}

    ids = [f"TP-{n}" for n in rng.sample(range(100000, 999999), 4)]
    ship_addr = {"line1": addr[0], "city": addr[1], "region": addr[2], "postal_code": addr[3], "country": addr[4]}

    def order(oid, status, items, placed, **kw):
        t = sum(x["quantity"] * x["unit_price_cents"] for x in items)
        return {"order_id": oid, "status": status, "placed_on": placed, "items": items, "subtotal_cents": t, "shipping_cents": 0 if t > 7500 else 695,
                "currency": "USD", "payment_method": rng.choice(["visa_ending_4410", "paypal", "mastercard_ending_0932", "apple_pay"]), "ship_to": ship_addr, "delivered_on": None, "tracking_number": None, "carrier": None} | kw

    carrier = rng.choice(CARRIERS)
    track = carrier[:2].upper() + "".join(rng.choices("0123456789", k=12))
    o_can = order(ids[0], "processing", [item(prods[0])], f"2026-12-{rng.randint(26, 27)}")
    o_adr = order(ids[1], "processing", [item(prods[1], rng.randint(1, 2)), item(prods[2])], f"2026-12-{rng.randint(24, 25)}")
    o_shp = order(ids[2], "shipped", [item(prods[3]), item(prods[4])], f"2026-12-{rng.randint(18, 21)}", tracking_number=track, carrier=carrier)
    o_del = order(ids[3], "delivered", [item(prods[5]), item(prods[6]), item(prods[7], rng.randint(1, 2))], f"2026-12-{rng.randint(3, 7):02d}",
                  delivered_on=f"2026-12-{rng.randint(10, 16)}", tracking_number=rng.choice(["NO", "PA", "BL"]) + "".join(rng.choices("0123456789", k=12)), carrier=rng.choice(CARRIERS))
    msgs, n_call = [], [0]

    def user(t): msgs.append({"role": "user", "content": t})
    def say(t): msgs.append({"role": "assistant", "content": t, "expect": None})
    def call(name, args, result, free=()):
        n_call[0] += 1
        m = tool_msgs(f"call_{i:03d}_{n_call[0]:02d}", name, args, result)
        m[0]["expect"] = {"name": name, "arguments": args, "free_text": list(free)}
        msgs.extend(m)

    # turn 1 and 2: identify, then list orders
    user(rng.choice([f"Hi there, I need some help with my account. My email is {email}.", f"Hello, {first} {last} here, {email}. I've got a few things to sort out.",
                     f"Hey, can you pull up my account? It's under {email}", f"Good morning. I need a hand with a couple of things. You should have me as {email}."]))
    call("lookup_customer", {"email": email}, {"customer_id": cus, "name": f"{first} {last}", "email": email, "member_since": f"20{rng.randint(19, 25)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}", "tier": rng.choice(["standard", "plus"]),
         "default_address": ship_addr, "subscriptions": [{"subscription_id": sub, "product": "Pantry Box", "status": sub_state, "price_cents": 3400, "next_box": "2027-01-05" if sub_state == "active" else None}], "notes": rng.choice(["", "Prefers email over phone.", "Left a 5-star review in October.", "Asked for plastic-free packaging."]), "open_tickets": 0})
    say(rng.choice([f"Thanks, {first}, I have your account open. What can I do for you?", f"Hello {first}, I found your account. How can I help today?"]))
    user(rng.choice(["Can you tell me what orders I have at the moment?", "Could you go through my recent orders with me?", "I've lost track of what I ordered this month. What do you see?", "Please check all my recent orders."]))
    call("list_orders", {"customer_id": cus}, {"customer_id": cus, "count": 4, "orders": sorted([o_can, o_adr, o_shp, o_del], key=lambda o: o["placed_on"], reverse=True), "has_more": False})
    say(f"You have four recent orders. {ids[0]} ({prods[0][0]}) and {ids[1]} ({prods[1][0]} and {prods[2][0]}) are still processing. {ids[2]} ({prods[3][0]} and {prods[4][0]}) has shipped, and {ids[3]} ({prods[5][0]}, {prods[6][0]} and {prods[7][0]}) was delivered on {o_del['delivered_on']}.")

    def t_track():
        user(rng.choice([f"Where is {ids[2]} right now?", f"The {prods[3][0]} still hasn't turned up. Where's the parcel?", f"When will the order with the {prods[4][0]} get here?"]))
        eta = rng.choice(["2026-12-29", "2026-12-30", "2026-12-31"]); c = rng.sample(CITIES, 3)
        call("track_shipment", {"tracking_number": track}, {"tracking_number": track, "carrier": carrier, "status": "in_transit", "expected_delivery": eta, "last_update": "2026-12-28T06:42:00Z", "events": [
            {"time": "2026-12-28T06:42:00Z", "location": c[0], "description": "Departed sorting facility"}, {"time": "2026-12-27T21:15:00Z", "location": c[0], "description": "Arrived at sorting facility"},
            {"time": "2026-12-26T13:03:00Z", "location": c[1], "description": "In transit to next facility"}, {"time": "2026-12-24T17:30:00Z", "location": c[2], "description": "Picked up by carrier"}], "signature_required": False})
        say(f"Your order {ids[2]} is moving. It left the {carrier} facility in {c[0]} this morning, and delivery is expected on {eta}.")

    def t_return():
        it = o_del["items"][0]; reason, texts = rng.choice([
            ("changed_mind", [f"I'd like to send back the {it['name']}. I just don't want it any more.", f"Please set up a return for the {it['name']}. I changed my mind about it, it's unused."]),
            ("wrong_size", [f"The {it['name']} is too big for the spot I had in mind. I want to return it.", f"Can you start a return for the {it['name']}? It doesn't fit in my cupboard."]),
            ("not_as_described", [f"The {it['name']} looks nothing like the photos on your product page. I want to return it.", f"I need to return the {it['name']}. The product page said a different colour from what I got."]),
            ("arrived_late", [f"The {it['name']} came after the birthday it was meant for, so I'd like to return it.", f"I needed the {it['name']} by the 8th and it arrived too late. Please set up a return."])])
        user(rng.choice(texts))
        rid = f"RET-{rng.randint(10000, 99999)}"
        call("create_return", {"order_id": ids[3], "sku": it["sku"], "reason": reason}, {"return_id": rid, "order_id": ids[3], "sku": it["sku"], "status": "label_sent", "label_sent_to": email, "ship_by": "2027-01-11", "expected_refund_cents": it["unit_price_cents"], "drop_off_points_nearby": rng.randint(2, 9)})
        say(f"The return for the {it['name']} is set up, and the label is on its way to {email}. Please post it by 11 January. The refund follows 5 to 7 business days after we receive it.")

    def t_refund():
        two = rng.random() < .5; it = o_del["items"][2 if two else 1]; q = it["quantity"]; amt = it["unit_price_cents"] * q
        both = "both of them" if q == 2 else "it"
        reason, texts = rng.choice([
            ("damaged", [f"The {it['name']} arrived broken{', both of them' if q == 2 else ''}. I'd like my money back.", f"I opened the box and the {it['name']} was smashed{', both units' if q == 2 else ''}. Please refund me."]),
            ("defective", [f"The {it['name']} stopped working after a week{', both of them' if q == 2 else ''}. I want a refund." if it["sku"][:3] in ("KTL", "GRD", "LMP", "FRT", "SCL", "BLD", "CLK") else f"The {it['name']} fell apart after a week of normal use{', both of them' if q == 2 else ''}. It's clearly faulty and I want a refund."]),
            ("missing_item", [f"The {it['name']} wasn't in the box{', neither of the two' if q == 2 else ''}. Can you refund {both}?"])])
        user(rng.choice(texts))
        call("issue_refund", {"order_id": ids[3], "sku": it["sku"], "amount_cents": amt, "reason": reason}, {"refund_id": f"RF-{rng.randint(100000, 999999)}", "order_id": ids[3], "sku": it["sku"], "amount_cents": amt, "currency": "USD", "status": "submitted", "method": o_del["payment_method"], "expected_by": "2027-01-07"})
        say(f"I'm sorry about that. I have refunded {usd(amt)} for the {it['name']} to your original payment method. It should appear within 5 to 7 business days.")

    def t_address():
        a = rng.choice([x for x in ADDR if x[0] != addr[0]])
        user(rng.choice([f"I'm moving this week. Please send {ids[1]} to {a[0]}, {a[1]}, {a[2]} {a[3]}, {a[5]} instead.", f"Can you change the delivery address on {ids[1]}? The new one is {a[0]}, {a[1]}, {a[2]}, {a[3]}, {a[5]}."]))
        new = {"line1": a[0], "city": a[1], "region": a[2], "postal_code": a[3], "country": a[4]}
        call("update_shipping_address", {"order_id": ids[1]} | new, {"order_id": ids[1], "status": "processing", "ship_to": new, "address_verified": True, "shipping_change_cents": 0, "estimated_ship_date": "2026-12-29"})
        say(f"Done. Order {ids[1]} will now go to {a[0]} in {a[1]}. It should ship tomorrow, and there is no extra charge.")

    def t_cancel():
        user(rng.choice([f"Please cancel {ids[0]}, I found one locally.", f"I don't need the {prods[0][0]} any more. Cancel that order please.", f"Cancel order {ids[0]} for me."]))
        t = o_can["subtotal_cents"] + o_can["shipping_cents"]
        call("cancel_order", {"order_id": ids[0]}, {"order_id": ids[0], "status": "cancelled", "cancelled_at": "2026-12-28T10:21:44Z", "refund": {"amount_cents": t, "method": o_can["payment_method"], "status": "authorisation_released"}, "restocked": True})
        say(f"Order {ids[0]} is cancelled. You will not be charged, and the pending {usd(t)} should drop off within 3 business days.")

    def t_sub():
        act = rng.choice(["pause", "cancel"]) if sub_state == "active" else rng.choice(["resume", "cancel"])
        user({"pause": rng.choice(["We're travelling in January. Can you put the Pantry Box on hold?", "Please pause my Pantry Box for now."]), "resume": rng.choice(["I'd like to start getting the Pantry Box again.", "Can you switch my Pantry Box back on?"]),
              "cancel": rng.choice(["Please cancel my Pantry Box subscription for good.", "I want to end the Pantry Box subscription completely."])}[act])
        st = {"pause": "paused", "resume": "active", "cancel": "cancelled"}[act]
        call("update_subscription", {"subscription_id": sub, "action": act}, {"subscription_id": sub, "product": "Pantry Box", "previous_status": sub_state, "status": st, "effective": "2026-12-28", "next_box": "2027-01-05" if act == "resume" else None, "fee_cents": 0})
        say({"pause": "Your Pantry Box is paused, and nothing will ship in January. You can leave it paused for up to 6 months at the same price.", "resume": "Your Pantry Box is active again. The next box ships on 5 January for $34.00.", "cancel": "Your Pantry Box is cancelled. There is no fee, and no more boxes will ship."}[act])

    def t_esc():
        team, pr, text, summ, sla = rng.choice([
            ("billing", "high", "There's a charge of $61.20 from you on my statement from last Tuesday that I don't recognise at all.", "Customer reports an unrecognised charge of $61.20 from last Tuesday.", "4 hours"),
            ("support_lead", "normal", "I'd rather talk to a real person about all this. Can you get me a manager?", "Customer asks to speak with a manager.", "1 business day"),
            ("legal", "high", "Honestly, my lawyer will be in touch about how you handled my last complaint.", "Customer says their lawyer will contact us about a previous complaint.", "4 hours"),
            ("safety", "urgent", "The plug on an appliance I got from you last year gave me an electric shock this morning.", "Customer reports an electric shock from the plug of an appliance bought last year.", "1 hour")])
        user(text)
        call("escalate_to_human", {"team": team, "priority": pr, "summary": summ}, {"ticket_id": f"ESC-{rng.randint(10000, 99999)}", "team": team, "priority": pr, "status": "queued", "position": rng.randint(1, 5), "reply_to": email}, free=["summary"])
        say(("Please unplug the appliance and stop using it. " if team == "safety" else "") + f"I have passed this to the right team, and they will write to {email} within {sla}.")

    pol = rng.sample(POLICY, 3); hlp = rng.sample(HELP, 2)
    def t_pol(k): return lambda: (user(rng.choice(pol[k][0])), say(rng.choice(pol[k][1])))
    def t_help(k):
        def f():
            q, title, body, ans = hlp[k]; user(rng.choice(q))
            call("search_help_center", {"query": title.lower()}, {"query": title.lower(), "results": [{"title": title, "article_id": f"HC-{rng.randint(1000, 9999)}", "updated": "2026-10-14", "body": body}, {"title": "Cleaning and care basics", "article_id": "HC-1002", "updated": "2026-05-02", "body": "Always check the label on the product first. Avoid bleach and scouring pads."}]}, free=["query"])
            say(ans)
        return f

    turns = rng.randint(6, 12)
    acts = [t_track, t_return, t_refund, t_address, t_cancel, t_sub, t_esc]
    pool = acts + [t_pol(0), t_pol(1), t_pol(2), t_help(0), t_help(1)]
    mid = rng.sample(pool, turns - 3)
    if t_esc in mid: mid.remove(t_esc); mid.append(t_esc)  # a hand-over comes last
    for t in mid: t()
    user(rng.choice(CLOSE[0])); say(rng.choice(CLOSE[1]))
    assert sum(m["role"] == "user" for m in msgs) == turns
    return {"id": f"conv-{i:03d}", "user_turns": turns, "messages": msgs}


def main():
    rng = random.Random(SEED)
    convs = [build(i, random.Random(rng.random())) for i in range(100)]
    order = list(range(100)); rng.shuffle(order)
    split = {"tune": sorted(order[:30]), "heldout": sorted(order[30:])}
    for name, idx in split.items():
        (HERE / f"{name}.jsonl").write_text("".join(json.dumps(convs[i], ensure_ascii=False) + "\n" for i in idx))
    (HERE / "tools.json").write_text(json.dumps(TOOLS, indent=1, ensure_ascii=False) + "\n")
    for name, idx in split.items():
        c = [convs[i] for i in idx]; a = [m for x in c for m in x["messages"] if m["role"] == "assistant"]
        print(name, len(c), "conversations", sum(x["user_turns"] for x in c), "user turns", len(a), "requests", sum(m["expect"] is not None for m in a), "tool calls expected")


if __name__ == "__main__":
    main()

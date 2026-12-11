# -*- coding: utf-8 -*-
# Delivery cost service v1
# TODO: refactor someday
import os, sys, json, time, math, random
import datetime
from flask import Flask, request

app = Flask(__name__)

ORDERS = []
LAST_ID = 0
DB = "orders.json"
DEBUG = True
counter = 0


def load():
    global ORDERS, LAST_ID
    try:
        f = open(DB, "r", encoding="utf-8")
        data = json.loads(f.read())
        f.close()
        ORDERS = data["orders"]
        LAST_ID = data["last_id"]
    except:
        ORDERS = []
        LAST_ID = 0


def save():
    try:
        f = open(DB, "w", encoding="utf-8")
        f.write(json.dumps({"orders": ORDERS, "last_id": LAST_ID}, ensure_ascii=False))
        f.close()
    except:
        print("cant save!!!")


def add_log(msg, logs=[]):
    logs.append(msg)
    if DEBUG:
        print("[LOG] %s" % msg)
    return logs


def check(w, d, t):
    errors = []
    if w == None or w == "":
        errors.append("Укажите вес")
    else:
        try:
            w = float(w)
            if w <= 0:
                errors.append("Вес должен быть больше 0")
            if t == "international":
                if w > 30:
                    errors.append("Вес не должен превышать %s кг" % 30)
            else:
                if w > 50:
                    errors.append("Вес не должен превышать %s кг" % 50)
        except:
            errors.append("Вес должен быть числом")
    if d == None or d == "":
        errors.append("Укажите расстояние")
    else:
        try:
            d = float(d)
            if d <= 0:
                errors.append("Расстояние должно быть больше 0")
            if d > 5000:
                errors.append("Расстояние не должно превышать %s км" % 5000)
            if t == "same_day" and d > 50:
                errors.append("Доставка день в день возможна до %s км" % 50)
        except:
            errors.append("Расстояние должно быть числом")
    if t not in ["standard", "express", "economy", "same_day", "international"]:
        errors.append("Неизвестный тариф")
    return errors


def calc(w, d, t, fragile, promo):
    # main calculation, dont touch!!!
    w = float(w)
    d = float(d)
    price = 0
    days = 0
    if t == "standard":
        price = 300 + 15 * w + 2 * d
        if fragile:
            price = price + price * 0.2
        if w > 20:
            price = price + 500
        if promo == "SALE10":
            price = price - price * 0.1
        elif promo == "SALE20":
            price = price - price * 0.2
        elif promo == "FIRST":
            price = price - 300
        if price < 250:
            price = 250
        days = 3 + int(d // 500)
    elif t == "express":
        price = (300 + 15 * w + 2 * d) * 1.8
        if fragile:
            price = price + price * 0.2
        if w > 20:
            price = price + 500
        if promo == "SALE10":
            price = price - price * 0.1
        elif promo == "SALE20":
            price = price - price * 0.2
        elif promo == "FIRST":
            price = price - 300
        if price < 250:
            price = 250
        days = 1 + int(d // 1000)
    elif t == "economy":
        price = 200 + 10 * w + 1.5 * d
        if fragile:
            price = price + price * 0.2
        if w > 20:
            price = price + 500
        if promo == "SALE10":
            price = price - price * 0.1
        elif promo == "SALE20":
            price = price - price * 0.2
        elif promo == "FIRST":
            price = price - 300
        if price < 250:
            price = 250
        days = 7 + int(d // 300)
    elif t == "same_day":
        price = 500 + 20 * w + 5 * d
        if fragile:
            price = price + price * 0.2
        if w > 20:
            price = price + 500
        if promo == "SALE10":
            price = price - price * 0.1
        elif promo == "SALE20":
            price = price - price * 0.2
        elif promo == "FIRST":
            price = price - 300
        if price < 250:
            price = 250
        days = 0
    elif t == "international":
        price = 1500 + 40 * w + 3 * d
        if fragile:
            price = price + price * 0.2
        if w > 20:
            price = price + 500
        if promo == "SALE10":
            price = price - price * 0.1
        elif promo == "SALE20":
            price = price - price * 0.2
        elif promo == "FIRST":
            price = price - 300
        if price < 250:
            price = 250
        days = 14
    else:
        price = -1
    return round(price, 2), days


PAGE = """
<html><head><meta charset="utf-8"><title>Доставка</title></head>
<body>
<h1>Расчёт стоимости доставки</h1>
<form method="post" action="/">
<label>Вес, кг <input name="weight" id="weight" value="%s"></label><br>
<label>Расстояние, км <input name="distance" id="distance" value="%s"></label><br>
<label>Тариф
<select name="tariff" id="tariff">
<option value="standard">Стандарт</option>
<option value="express">Экспресс</option>
<option value="economy">Эконом</option>
<option value="same_day">День в день</option>
<option value="international">Международный</option>
</select></label><br>
<label><input type="checkbox" name="fragile" id="fragile"> Хрупкий груз</label><br>
<label>Промокод <input name="promo" id="promo" value=""></label><br>
<button type="submit" name="action" value="quote" id="quote-btn">Рассчитать</button>
<button type="submit" name="action" value="order" id="order-btn">Оформить заказ</button>
</form>
%s
<h2>Заказы</h2>
<table id="orders" border="1">
<tr><th>№</th><th>Тариф</th><th>Вес</th><th>Расстояние</th><th>Цена</th><th>Срок</th><th>Статус</th></tr>
%s
</table>
</body></html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    global LAST_ID, counter
    load()
    result = ""
    w = ""
    d = ""
    counter = counter + 1
    unused = datetime.datetime.now()
    if request.method == "POST":
        w = request.form.get("weight", "").strip().replace(",", ".")
        d = request.form.get("distance", "").strip().replace(",", ".")
        t = request.form.get("tariff", "standard")
        fragile = request.form.get("fragile") != None
        promo = request.form.get("promo", "").strip().upper()
        action = request.form.get("action", "quote")
        errors = check(w, d, t)
        if promo != "" and promo not in ["SALE10", "SALE20", "FIRST"]:
            errors.append("Неизвестный промокод")
        if len(errors) > 0:
            result = '<div id="errors" style="color:red">'
            for e in errors:
                result = result + "<p class='error'>" + e + "</p>"
            result = result + "</div>"
            add_log("validation failed: %s" % errors)
        else:
            price, days = calc(w, d, t, fragile, promo)
            if days == 0:
                days_text = "сегодня"
            elif days == 1:
                days_text = "1 день"
            elif days < 5:
                days_text = "%d дня" % days
            else:
                days_text = "%d дней" % days
            if action == "order":
                LAST_ID = LAST_ID + 1
                order = {
                    "id": LAST_ID,
                    "tariff": t,
                    "weight": float(w),
                    "distance": float(d),
                    "fragile": fragile,
                    "promo": promo,
                    "price": price,
                    "days": days,
                    "status": "NEW",
                }
                ORDERS.append(order)
                save()
                add_log("order created %s" % LAST_ID)
                result = '<div id="result"><p>Заказ №%s оформлен. Стоимость: %.2f руб., срок: %s</p></div>' % (
                    LAST_ID,
                    price,
                    days_text,
                )
            else:
                add_log("quote %s %s %s = %s" % (t, w, d, price))
                result = '<div id="result"><p>Стоимость: %.2f руб., срок: %s</p></div>' % (price, days_text)
    rows = ""
    for o in ORDERS:
        if o["days"] == 0:
            dt = "сегодня"
        elif o["days"] == 1:
            dt = "1 день"
        elif o["days"] < 5:
            dt = "%d дня" % o["days"]
        else:
            dt = "%d дней" % o["days"]
        rows = rows + "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%.2f</td><td>%s</td><td>%s</td></tr>" % (
            o["id"],
            o["tariff"],
            o["weight"],
            o["distance"],
            o["price"],
            dt,
            o["status"],
        )
    return PAGE % (w, d, result, rows)


def cli():
    global LAST_ID
    load()
    print("=== Доставка (консоль) ===")
    while True:
        w = input("Вес, кг (q - выход): ")
        if w == "q":
            break
        d = input("Расстояние, км: ")
        t = input("Тариф (standard/express/economy/same_day/international): ")
        fr = input("Хрупкий? (y/n): ")
        promo = input("Промокод: ").strip().upper()
        errors = check(w, d, t)
        if promo != "" and promo not in ["SALE10", "SALE20", "FIRST"]:
            errors.append("Неизвестный промокод")
        if len(errors) > 0:
            for e in errors:
                print("Ошибка: " + e)
            continue
        price, days = calc(w, d, t, fr == "y", promo)
        print("Стоимость: %.2f руб., срок: %s дн." % (price, days))
        ok = input("Оформить заказ? (y/n): ")
        if ok == "y":
            LAST_ID = LAST_ID + 1
            ORDERS.append(
                {
                    "id": LAST_ID,
                    "tariff": t,
                    "weight": float(w),
                    "distance": float(d),
                    "fragile": fr == "y",
                    "promo": promo,
                    "price": price,
                    "days": days,
                    "status": "NEW",
                }
            )
            save()
            print("Заказ №%s оформлен" % LAST_ID)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "cli":
        cli()
    else:
        app.run(debug=True, port=5000)

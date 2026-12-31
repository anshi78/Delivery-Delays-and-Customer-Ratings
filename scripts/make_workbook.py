"""Build analysis/delivery_ratings.xlsx: a PivotTable, a two-criteria lookup and a chart.

Reads olist.db (built by sql/01_build.sql) and drives Excel itself through COM, so the
PivotTable in the saved file is a real PivotTable part, not a formatted range.

Requires Windows with Microsoft Excel installed, and pywin32:
    python -I scripts/make_workbook.py --db olist.db --out analysis/delivery_ratings.xlsx

The built workbook is committed, so this script is only needed to rebuild it.
"""
import argparse
import os
import sqlite3
import sys

ROUTES_SQL = """
SELECT seller_state, customer_state,
       COUNT(*)                                                   AS orders,
       SUM(is_late)                                               AS late_orders,
       SUM(CASE WHEN is_low_rating IS NOT NULL THEN 1 ELSE 0 END) AS reviews,
       SUM(COALESCE(is_low_rating, 0))                            AS low_rated,
       SUM(CASE WHEN is_late = 1 AND is_low_rating = 1 THEN 1 ELSE 0 END)
                                                                  AS late_low_rated,
       ROUND(AVG(CASE WHEN is_late = 1 THEN delay_days END), 2)   AS avg_delay_when_late,
       ROUND(AVG(actual_days), 2)                                 AS avg_actual_days,
       ROUND(AVG(promised_days), 2)                               AS avg_promised_days
FROM fact_delivery
WHERE n_sellers = 1 AND seller_state IS NOT NULL AND customer_state IS NOT NULL
GROUP BY seller_state, customer_state
ORDER BY orders DESC
"""

BANDS_SQL = """
SELECT delay_band, COUNT(*) AS orders,
       SUM(CASE WHEN is_low_rating IS NOT NULL THEN 1 ELSE 0 END) AS reviews,
       SUM(COALESCE(is_low_rating, 0))                            AS low_rated
FROM fact_delivery
WHERE delay_band IS NOT NULL
GROUP BY delay_band
ORDER BY delay_band
"""

# Excel constants (xlrd-style enums, spelled out so the script reads without a lookup)
XL_DATABASE, XL_ROW_FIELD, XL_PAGE_FIELD, XL_DATA_FIELD = 1, 1, 3, 4
XL_SUM = -4157
XL_OPENXML = 51
XL_VALIDATE_LIST, XL_BETWEEN, XL_STOP = 3, 1, 1
XL_COLUMN_CLUSTERED = 51
XL_CATEGORY, XL_VALUE = 1, 2
FONT = "Arial"


def fetch(db):
    con = sqlite3.connect(db)
    try:
        routes = con.execute(ROUTES_SQL).fetchall()
        bands = con.execute(BANDS_SQL).fetchall()
    finally:
        con.close()
    if not routes or not bands:
        sys.exit("No rows. Run sql/01_build.sql against this database first.")
    return routes, bands


def write_grid(sheet, top_left_row, rows, header=None):
    """Write a list of tuples in one COM round trip per block."""
    data = ([header] + [list(r) for r in rows]) if header else [list(r) for r in rows]
    n_rows, n_cols = len(data), len(data[0])
    ragged = {len(r) for r in data}
    if len(ragged) != 1:
        raise ValueError(f"rows have differing widths {sorted(ragged)}; Excel would drop them")
    rng = sheet.Range(
        sheet.Cells(top_left_row, 1), sheet.Cells(top_left_row + n_rows - 1, n_cols)
    )
    rng.Value = data
    return n_rows, n_cols


def build(db, out):
    import win32com.client as win32

    routes, bands = fetch(db)
    out = os.path.abspath(out)
    if os.path.exists(out):
        os.remove(out)

    excel = win32.gencache.EnsureDispatch("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    try:
        wb = excel.Workbooks.Add()
        while wb.Sheets.Count > 1:
            wb.Sheets(wb.Sheets.Count).Delete()

        # ---------------------------------------------------------------- Routes
        ws = wb.Sheets(1)
        ws.Name = "Routes"
        header = [
            "key", "seller_state", "customer_state", "orders", "late_orders",
            "reviews", "low_rated", "late_low_rated", "avg_delay_when_late",
            "avg_actual_days", "avg_promised_days",
        ]
        body = [[f"{r[0]}|{r[1]}"] + list(r) for r in routes]
        n_rows, n_cols = write_grid(ws, 1, body, header)
        last = n_rows  # header occupies row 1

        # rates as formulas, so the sheet recalculates if a count is corrected
        ws.Range("L1").Value = "late_rate"
        ws.Range("M1").Value = "low_rating_rate"
        ws.Range(f"L2:L{last}").Formula = "=IFERROR(E2/D2,\"\")"
        ws.Range(f"M2:M{last}").Formula = "=IFERROR(G2/F2,\"\")"
        ws.Range(f"L2:M{last}").NumberFormat = "0.0%"
        n_cols = 13

        tbl = ws.ListObjects.Add(
            SourceType=1,
            Source=ws.Range(ws.Cells(1, 1), ws.Cells(last, n_cols)),
            XlListObjectHasHeaders=1,
        )
        tbl.Name = "tblRoutes"
        tbl.TableStyle = "TableStyleMedium2"
        ws.Columns("A:M").AutoFit()
        try:  # cosmetic only, and not available on every Excel build
            ws.Rows(2).Select()
            excel.ActiveWindow.FreezePanes = True
        except Exception:
            pass
        ws.Range("A1").Select()

        # ---------------------------------------------------------------- Pivot
        pv = wb.Sheets.Add(After=ws)
        pv.Name = "Pivot"
        cache = wb.PivotCaches().Create(SourceType=XL_DATABASE, SourceData="tblRoutes")
        pt = cache.CreatePivotTable(TableDestination=pv.Range("A6"), TableName="ptRoutes")
        pt.PivotFields("customer_state").Orientation = XL_PAGE_FIELD
        f = pt.PivotFields("seller_state")
        f.Orientation = XL_ROW_FIELD
        f.Position = 1

        # ratio of sums, not a mean of rates: the only correct way to roll a rate up
        pt.CalculatedFields().Add("Late rate", "=late_orders/orders")
        pt.CalculatedFields().Add("Low-rating rate", "=low_rated/reviews")

        # a data field's caption may not match any field name, so these are reworded
        for src, caption, fmt in [
            ("orders", "Deliveries", "#,##0"),
            ("late_orders", "Late", "#,##0"),
            ("late_low_rated", "Late & low-rated", "#,##0"),
            ("Late rate", "Late %", "0.0%"),
            ("Low-rating rate", "Low-rating %", "0.0%"),
        ]:
            df = pt.AddDataField(pt.PivotFields(src), caption, XL_SUM)
            df.NumberFormat = fmt

        pt.PivotFields("seller_state").AutoSort(2, "Late & low-rated")  # 2 = descending
        pt.ColumnGrand = True
        pt.RowGrand = True

        pv.Range("A1").Value = "Late deliveries by seller state"
        pv.Range("A2").Value = (
            "Rates are sums divided by sums, as calculated fields - averaging the "
            "per-route rates would weight a 12-order route like a 30,000-order one."
        )
        pv.Range("A3").Value = (
            "Use the customer_state filter in B4 to read one destination at a time."
        )
        pv.Range("A1").Font.Size = 14
        pv.Range("A1").Font.Bold = True
        pv.Columns("A:F").AutoFit()

        # ---------------------------------------------------------------- Lookup
        lk = wb.Sheets.Add(After=pv)
        lk.Name = "Lookup"
        origins = sorted({r[0] for r in routes})
        dests = sorted({r[1] for r in routes})

        lk.Range("A1").Value = "Route scorecard"
        lk.Range("A1").Font.Size = 14
        lk.Range("A1").Font.Bold = True
        lk.Range("A2").Value = (
            "Pick a seller state and a customer state. Figures are pulled from the "
            "Routes table with INDEX/MATCH on a composite key."
        )
        lk.Range("A4").Value = "Seller state (from)"
        lk.Range("A5").Value = "Customer state (to)"
        lk.Range("A6").Value = "Lookup key"
        lk.Range("B4").Value = "SP"
        lk.Range("B5").Value = "RJ"
        lk.Range("B6").Formula = '=B4&"|"&B5'

        for cell, items in (("B4", origins), ("B5", dests)):
            v = lk.Range(cell).Validation
            v.Delete()
            v.Add(Type=XL_VALIDATE_LIST, AlertStyle=XL_STOP, Operator=XL_BETWEEN,
                  Formula1=",".join(items))
            v.InputTitle = "Pick a state"
            v.InputMessage = "Two-letter Brazilian state code."
        for cell in ("B4", "B5"):
            lk.Range(cell).Font.Color = 0xFF0000  # BGR: blue, the input convention
            lk.Range(cell).Interior.Color = 0x00FFFF  # yellow fill: fill these in

        rows = [
            ("Delivered orders", "=IFERROR(INDEX(tblRoutes[orders],MATCH($B$6,tblRoutes[key],0)),\"no such route\")", "#,##0"),
            ("Late orders", "=IFERROR(INDEX(tblRoutes[late_orders],MATCH($B$6,tblRoutes[key],0)),\"\")", "#,##0"),
            ("Late rate", "=IFERROR(INDEX(tblRoutes[late_rate],MATCH($B$6,tblRoutes[key],0)),\"\")", "0.0%"),
            ("Reviews", "=IFERROR(INDEX(tblRoutes[reviews],MATCH($B$6,tblRoutes[key],0)),\"\")", "#,##0"),
            ("Low-rating rate", "=IFERROR(INDEX(tblRoutes[low_rating_rate],MATCH($B$6,tblRoutes[key],0)),\"\")", "0.0%"),
            ("Late AND low-rated orders", "=IFERROR(INDEX(tblRoutes[late_low_rated],MATCH($B$6,tblRoutes[key],0)),\"\")", "#,##0"),
            ("Average delay when late (days)", "=IFERROR(INDEX(tblRoutes[avg_delay_when_late],MATCH($B$6,tblRoutes[key],0)),\"\")", "0.0"),
            ("Average days taken", "=IFERROR(INDEX(tblRoutes[avg_actual_days],MATCH($B$6,tblRoutes[key],0)),\"\")", "0.0"),
            ("Average days promised", "=IFERROR(INDEX(tblRoutes[avg_promised_days],MATCH($B$6,tblRoutes[key],0)),\"\")", "0.0"),
        ]
        r0 = 8
        lk.Range(f"A{r0-1}").Value = "Route figures"
        lk.Range(f"A{r0-1}").Font.Bold = True
        for i, (label, formula, fmt) in enumerate(rows):
            lk.Range(f"A{r0+i}").Value = label
            c = lk.Range(f"B{r0+i}")
            c.Formula = formula
            c.NumberFormat = fmt

        # context: how this route ranks, and how it compares with the whole marketplace
        r1 = r0 + len(rows) + 1
        lk.Range(f"A{r1}").Value = "Context"
        lk.Range(f"A{r1}").Font.Bold = True
        ctx = [
            ("Rank by late & low-rated (1 = worst)",
             "=IFERROR(COUNTIFS(tblRoutes[late_low_rated],\">\"&$B$13)+1,\"\")", "#,##0"),
            ("Routes in the table", "=ROWS(tblRoutes[key])", "#,##0"),
            ("Marketplace late rate", "=SUM(tblRoutes[late_orders])/SUM(tblRoutes[orders])", "0.0%"),
            ("This route minus marketplace",
             f"=IFERROR($B$10-$B${r1+3},\"\")", "0.0%;[Red]-0.0%"),
            ("Verdict",
             f'=IF($B$8="no such route","No orders on this route",'
             f'IF($B$10>$B${r1+3}*1.5,"Worse than the marketplace - investigate the carrier",'
             f'IF($B$10<$B${r1+3}*0.75,"Better than the marketplace",'
             f'"Close to the marketplace average")))', "General"),
        ]
        for i, (label, formula, fmt) in enumerate(ctx):
            lk.Range(f"A{r1+1+i}").Value = label
            c = lk.Range(f"B{r1+1+i}")
            c.Formula = formula
            c.NumberFormat = fmt
        lk.Columns("A:B").AutoFit()
        lk.Range("B4").Select()

        # ---------------------------------------------------------------- Chart
        ch = wb.Sheets.Add(After=lk)
        ch.Name = "Delay bands"
        ch.Range("A1").Value = "Low-rating rate by how late the order was"
        ch.Range("A1").Font.Size = 14
        ch.Range("A1").Font.Bold = True
        ch.Range("A2").Value = (
            "Arriving early buys almost nothing. The rate crosses 50% on the third late day."
        )
        # the header must be exactly as wide as the query's rows: a jagged array
        # is rejected by Excel without raising, leaving the block silently empty
        bhead = ["Delay band", "Orders", "Reviews", "Low-rated"]
        nb, _ = write_grid(ch, 4, [list(b) for b in bands], bhead)
        blast = 4 + nb - 1
        ch.Range("E4").Value = "Low-rating rate"
        ch.Range(f"E5:E{blast}").Formula = "=IFERROR(D5/C5,\"\")"
        ch.Range(f"E5:E{blast}").NumberFormat = "0.0%"
        ch.Range(f"B5:D{blast}").NumberFormat = "#,##0"
        ch.Columns("A:E").AutoFit()

        co = ch.ChartObjects().Add(420, 20, 620, 360)
        chart = co.Chart
        chart.ChartType = XL_COLUMN_CLUSTERED
        chart.SetSourceData(
            Source=ch.Range(ch.Cells(4, 1), ch.Cells(blast, 1)).Resize(nb, 1)
        )
        # one series: the rate, categories from the band labels
        while chart.SeriesCollection().Count > 0:
            chart.SeriesCollection(1).Delete()
        s = chart.SeriesCollection().NewSeries()
        s.Name = "Low-rating rate"
        s.Values = ch.Range(f"E5:E{blast}")
        s.XValues = ch.Range(f"A5:A{blast}")
        s.HasDataLabels = True
        s.DataLabels().NumberFormat = "0%"
        s.DataLabels().Font.Size = 9

        chart.HasTitle = True
        chart.ChartTitle.Text = "Low-rating rate by delay band"
        chart.ChartTitle.Font.Size = 13
        chart.HasLegend = False
        chart.Axes(XL_VALUE).HasTitle = True
        chart.Axes(XL_VALUE).AxisTitle.Text = "Share of reviews scoring 1-2"
        chart.Axes(XL_VALUE).TickLabels.NumberFormat = "0%"
        chart.Axes(XL_VALUE).MaximumScale = 1
        chart.Axes(XL_CATEGORY).HasTitle = True
        chart.Axes(XL_CATEGORY).AxisTitle.Text = "Delivery against the promised date"
        chart.Axes(XL_CATEGORY).TickLabels.Font.Size = 8
        chart.ChartArea.Format.Line.Visible = False
        ch.Range("A1").Select()

        # ---------------------------------------------------------------- Read me
        rm = wb.Sheets.Add(Before=wb.Sheets(1))
        rm.Name = "Read me"
        notes = [
            ["Delivery delays and customer ratings - Excel companion", ""],
            ["", ""],
            ["What this is", "A portfolio study on public data. NOT work commissioned by Olist."],
            ["Source", "Olist Brazilian E-Commerce (Kaggle), CC BY-NC-SA 4.0 - non-commercial, credit required."],
            ["Period", "Orders purchased September 2016 to August 2018. Brazilian marketplace."],
            ["Built from", "olist.db, via sql/01_build.sql. Rebuild with scripts/make_workbook.py."],
            ["", ""],
            ["Sheet", "What it holds"],
            ["Routes", "One row per seller state - customer state pair, single-seller orders only. The source table for everything else."],
            ["Pivot", "PivotTable over tblRoutes. Rates are calculated fields (sum/sum), filterable by destination state."],
            ["Lookup", "Type an origin and destination; INDEX/MATCH on a composite key pulls that route's figures."],
            ["Delay bands", "The headline finding and its chart: the low-rating rate against how late the order was."],
            ["", ""],
            ["Marketplace figures", ""],
            ["Delivered orders on a single-seller route", "=SUM(tblRoutes[orders])"],
            ["Late orders", "=SUM(tblRoutes[late_orders])"],
            ["On-time rate", "=1-SUM(tblRoutes[late_orders])/SUM(tblRoutes[orders])"],
            ["Reviews", "=SUM(tblRoutes[reviews])"],
            ["Low-rating rate (1-2 stars)", "=SUM(tblRoutes[low_rated])/SUM(tblRoutes[reviews])"],
            ["Late AND low-rated orders", "=SUM(tblRoutes[late_low_rated])"],
            ["Why these differ from the dashboard",
             "The dashboard reports all 96,470 delivered orders. This workbook is built on the "
             "95,195 that came from a single seller, the only ones that carry one route."],
            ["", ""],
            ["Reading it honestly", "These are associations, not proof of cause. A late order may also have been damaged or wrongly described."],
            ["", "Multi-seller orders (1,275 delivered) carry no single route and are excluded from this workbook."],
            ["", "Blue cells on Lookup are the only ones to type in. Everything else is a formula."],
        ]
        rm.Range(rm.Cells(1, 1), rm.Cells(len(notes), 2)).Value = notes
        for i, (_, v) in enumerate(notes, start=1):
            if isinstance(v, str) and v.startswith("="):
                rm.Cells(i, 2).Formula = v
                rm.Cells(i, 2).NumberFormat = "0.0%" if "rate" in notes[i - 1][0].lower() else "#,##0"
        rm.Range("A1").Font.Size = 16
        rm.Range("A1").Font.Bold = True
        rm.Range("A3:A6").Font.Bold = True
        rm.Range("A8:B8").Font.Bold = True
        rm.Range("A14").Font.Bold = True
        rm.Range("A23").Font.Bold = True
        rm.Columns("A").ColumnWidth = 42
        rm.Columns("B").ColumnWidth = 96
        rm.Range("B3:B24").WrapText = False
        rm.Range("A1").Select()

        for sheet in wb.Sheets:
            sheet.Cells.Font.Name = FONT
        wb.Sheets("Read me").Activate()

        wb.SaveAs(out, FileFormat=XL_OPENXML)
        wb.Close(SaveChanges=False)
        print(f"wrote {out}")
        print(f"  routes: {len(routes)} rows, bands: {len(bands)} rows")
    finally:
        excel.Quit()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="olist.db")
    ap.add_argument("--out", default="analysis/delivery_ratings.xlsx")
    build(*vars(ap.parse_args()).values())

# FinFolio | Goal-based robo-advisory for Pakistan

Financial Innovation and Technology • Assignment 4. A Streamlit teaching prototype for fictional profiles. No order routing, account opening or personal advice.

## Market-wide screener

The reference directory covers 760 unique screener entries on 22 December 2026, including rights, NC flags and non-equity records. This is not a count of actively traded companies. The public classroom build uses made-up numbers per symbol, not historical or live prices. No real transactions. In Market research, search every symbol, view rejection reasons and compare companies by sector. Nine ETFs and 308 dated debt records have separate directories. Private debt is not a retail offer. A bond maturity is not an estimate of yield or credit risk.

To demonstrate a higher-risk case, select Long-term wealth, 84 months, Medium, flexible and Momentum. Change Medium to High. For a still-unfunded goal this increases target stock exposure including funds from 20% to 40%. Now reduce the deadline to 36 months and untick flexibility. The model no longer allocates to equities. Inputs are fictional.

Only ordinary-share candidates in ALLSHR with positive prices and P/E can pass. Noncompliance flags, rights and special listings are screened out using source fields and name heuristics. Islamic mode adds a KMI All Share membership check, not independent certification. The Low, Medium and High thresholds for average 30-day volume are 100,000, 50,000 and 15,000 shares. P/E ceilings are 15, 25 and 45. Annual price change floors are −20%, −35% and −55%. Dividends requires 3% yield. Momentum requires positive one-year change. See Market research for exact percentile weights. Risk settings are policy assumptions, not measured volatility or promises. No forecast is based on the rank. Real data may include stale entries, illiquid issues or corporate action distortions.

## Mutual funds & ETFs

Open Mutual funds & ETFs to see the role and inclusion reason for each product. For a medium-risk 84-month fixed goal, switch the equity fund preference between Meezan Pakistan ETF and [Meezan Islamic Fund](https://www.almeezangroup.com/regular-investor/mutual-funds/meezan-islamic-fund/). With Islamic-only off, [NIT Pakistan Gateway ETF](https://dps.psx.com.pk/etf/NITGETF) is also available. This choice changes the fund within the risk limit. The fee comparison uses fictional charges, separate from the projection. See the [PSX ETF guide](https://www.psx.com.pk/psx/product-and-services/products/exchange-traded-funds-etfs).

## Demonstration

1. Start with Umrah in 48 months, PKR 600,000 today, 7% cost growth, PKR 100,000 saved, PKR 16,000 monthly budget, medium loss tolerance, fixed date and Islamic mode. The ceiling of the future cost is PKR 786,478. Saving PKR 14,302 monthly covers that amount at zero return. The example model allocates 80% to Meezan Cash Fund, 10% to Meezan Gold Fund and 10% to liquid cash. Negative returns can create a shortfall.
2. Shorten the deadline to three months. The plan switches to cash and reports the funding gap. It never increases risk to close a gap.
3. Change to Dividend income, 84 months, a flexible deadline, medium tolerance and conventional mode. Enter a desired capital sum. Inspect the ETF, Treasury bills and capped individual positions. Compare an existing holding to show an add, reduce or hold action. This models accumulation, not dividend withdrawals.
4. Open Market research. Check dates, failed filters and external ratings. The target comparison accepts manually verified inputs. It does not automatically import broker recommendations.
5. Open Business Analytics. With 1,000 monthly users, 20% conversion at PKR 299 and two university contracts, the model produces PKR 79,800 revenue, PKR 135,000 costs and a PKR 55,200 loss. Positive incremental contribution of PKR 24.80 gives a break-even estimate of 3,226 users.

## How it works

The monthly budget is after obligations and emergency savings. Cash required at zero return equals the inflated target less current dedicated savings, divided by remaining months, rounded up. Actual deposits are capped at budget. Annual return assumptions are converted to effective monthly rates. The projection assumes monthly rebalancing with no transaction costs. Check the stress path. No forecast is guaranteed.

For more than one year, stock exposure starts at 0/20/40% for low/medium/high tolerance, capped at 0% for fixed goals under five years, 10% if flexible, and 15% for longer fixed goals. Gold is 0% for low tolerance, otherwise 10% for Umrah and 5% elsewhere. These are classroom assumptions. Gold can fall and is not a currency hedge guaranteed to match travel costs. At five years or longer, up to five sector leaders can take up to 2% each at Medium or 4% at High, never more than half the total equity exposure combined. Unused equity stays in the fund. Fund holdings may overlap. Compare the adverse scenario with your deadline. Prices and weights are educational.

## Sources and limits

- [PSX screener](https://dps.psx.com.pk/screener), [debt](https://dps.psx.com.pk/debt-market), [exchange data conditions](https://www.psx.com.pk/psx/product-and-services/data-services-vending). Only with appropriate rights set PSX_AUTHORIZED to true in server secrets for source retrieval. It replaces practice figures and refreshes the symbol universe. The page clock cannot verify trade freshness. Individual checks require a matched quote within five days. Changes to source HTML can interrupt the feed. No fabricated substitution on a feed error.
- [SBP](https://www.sbp.org.pk/) auction table, with a clearly marked [9 December 2026 historical fallback](https://mettisglobal.news/Key-Pakistan-Market-Stats-and-Economic-Indicators-65769). [InvestPak](https://investpak.sbp.org.pk/market_treasury_bills/pages) explains denominations. Yields are displayed for context only.
- [Cash fund](https://www.almeezangroup.com/regular-investor/mutual-funds/meezan-cash-fund/), [Gold fund](https://www.almeezangroup.com/regular-investor/mutual-funds/meezan-gold-fund/) and [ETF](https://dps.psx.com.pk/etf/MZNPETF). The product list is illustrative and does not compare all providers.
- [SECP licensing](https://www.secp.gov.pk/licensing/capital-markets/securities-advisors-and-futures-advisor/). Seek qualified regulatory review before offering advice to real clients.

## Run or update

Use Python 3.12. Run `pip install -r requirements.txt`, then `streamlit run app.py`. Run `python test_plan.py` to check model invariants. Keep GEMINI_API_KEY in Streamlit Secrets only. Gemini can explain the plan with consent. It has no control over weights. Never upload credentials. For an existing FinFolio deployment with the original requirements and theme, replace the root app.py, then update README.md. Keep the old commit for rollback. Only use fictional data.

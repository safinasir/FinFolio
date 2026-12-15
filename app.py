import streamlit as st
import pandas as pd
import plotly.express as px

# PAGE CONFIGURATION
st.set_page_config(
    page_title="FinFolio",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# APPLICATION DESIGN
st.markdown("""

<style>

.stApp {
    background-color: #F3F7F6;
    color: #103A3D;
}

.block-container {
    max-width: 100% !important;
    padding: 2rem 3rem 3rem 3rem;
}

[data-testid="stHeader"] {
    background-color: transparent;
}

/* Premium welcome banner */

.hero {
    background: linear-gradient(
        135deg, #0B292D, #145D59, #168578
    );
    padding: 55px 25px;
    border-radius: 24px;
    text-align: center;
    margin-bottom: 35px;
    box-shadow: 0 10px 25px rgba(16,58,61,0.15);
}

.hero h1 {
    font-size: clamp(42px, 6vw, 82px);
    font-weight: 800;
    letter-spacing: -2px;
    color: white !important;
    margin: 0;
}

.hero p {
    font-size: clamp(16px, 2vw, 22px);
    color: #D7F5EC !important;
    margin-top: 10px;
}

/* Headings and typography */

[data-testid="stMain"] h2 {
    font-size: 34px;
    font-weight: 750;
    text-align: center;
    color: #103A3D;
    padding-top: 15px;
    padding-bottom: 10px;
}

[data-testid="stMain"] h3 {
    font-size: 24px;
    color: #103A3D;
    font-weight: 700;
}

[data-testid="stMarkdownContainer"] p {
    line-height: 1.7;
}

/* Premium financial metric cards */

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #DFE9E5;
    padding: 24px 18px;
    border-radius: 18px;
    box-shadow: 0 5px 18px rgba(16,58,61,0.06);
    min-height: 115px;
}

[data-testid="stMetricValue"] {
    color: #12675F;
    font-size: 28px;
    font-weight: 750;
}

[data-testid="stMetricLabel"] {
    color: #345E5B;
    font-weight: 500;
}

/* Sidebar design */

[data-testid="stSidebar"] {
    background: #E5F0ED;
    border-right: 1px solid #CADFD8;
}

[data-testid="stSidebar"] h1 {
    font-size: 34px;
    color: #103A3D;
    font-weight: 800;
}

[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #103A3D;
}

/* Buttons */

.stButton > button {
    background: #126F65;
    color: white;
    border: none;
    border-radius: 12px;
    padding: 12px 22px;
    font-weight: 600;
    min-height: 45px;
}

.stButton > button:hover {
    background: #103A3D;
    color: white;
}

/* Charts, tables and alerts */

[data-testid="stPlotlyChart"] {
    background: white;
    border-radius: 16px;
    padding: 12px;
    border: 1px solid #DFE9E5;
}

[data-testid="stAlert"] {
    border-radius: 12px;
}

[data-testid="stChatMessage"] {
    border-radius: 16px;
    padding: 18px;
}

/* Responsive mobile design */

@media (max-width: 768px) {

    .block-container {
        padding: 1rem !important;
    }

    .hero {
        padding: 35px 15px;
    }

    [data-testid="stMetricValue"] {
        font-size: 22px;
    }

    [data-testid="stMain"] h2 {
        font-size: 26px;
    }
}

</style>

""", unsafe_allow_html=True)

# MAIN TITLE
st.markdown("""
<div class="hero">
    <h1>FinFolio</h1>
    <p>Plan Smart. Invest Wisely. Grow Confidently.</p>
    <p>AI-Powered Financial Intelligence & WealthTech</p>
</div>
""", unsafe_allow_html=True)

# SIDEBAR
st.sidebar.title("FinFolio")
st.sidebar.caption("Your Personal Wealth Companion")

page = st.sidebar.radio(
    "Navigation",
    ["Financial Dashboard", "Investment Readiness", "Financial Digital Twin", "Scenario Lab", "Goal Planner", "Virtual Portfolio", "FinFolio AI", "Business Analytics"]
)

st.sidebar.divider()
st.sidebar.subheader("Your Financial Profile")
st.sidebar.caption("Use fictional financial information.")

income = st.sidebar.number_input(
    "Monthly Income (PKR)",
    min_value=0,
    value=65000,
    step=1000
)

expenses = st.sidebar.number_input(
    "Monthly Expenses (PKR)",
    min_value=0,
    value=42000,
    step=1000
)

debt = st.sidebar.number_input(
    "Monthly Debt Payments (PKR)",
    min_value=0,
    value=5000,
    step=500
)

savings = st.sidebar.number_input(
    "Emergency Savings (PKR)",
    min_value=0,
    value=80000,
    step=1000
)

reserve_months = st.sidebar.slider(
    "Emergency Reserve Months", 3, 12, 3
)

# FINANCIAL CALCULATIONS
surplus = income - expenses - debt

emergency_target = (expenses + debt) * reserve_months

if emergency_target > 0:
    progress = min(savings / emergency_target, 1.0)
else:
    progress = 1.0

if surplus <= 0:
    status = "Improve your cash flow first"
    investment_capacity = 0
elif savings < emergency_target:
    status = "Build your emergency fund first"
    investment_capacity = 0
else:
    status = "Ready for further investment assessment"
    investment_capacity = surplus

# FINANCIAL DASHBOARD
if page == "Financial Dashboard":

    st.header("Your Financial Overview")
    st.write("Understand your money before making investment decisions.")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Monthly Income", f"PKR {income:,}")
    col2.metric("Monthly Expenses", f"PKR {expenses:,}")
    col3.metric("Monthly Surplus", f"PKR {surplus:,}")
    col4.metric("Emergency Savings", f"PKR {savings:,}")

    st.divider()

    left, right = st.columns([2, 1])

    with left:
        st.subheader("Monthly Cash Flow")

        data = pd.DataFrame({
            "Category": [
                "Income",
                "Expenses",
                "Debt Payments",
                "Surplus"
            ],
            "Amount": [
                income,
                expenses,
                debt,
                surplus
            ]
        })

        fig = px.bar(
            data,
            x="Category",
            y="Amount",
            color="Category",
            text_auto=True,
            color_discrete_sequence=[
                "#168578",
                "#E6A15C",
                "#668F99",
                "#123D40"
            ]
        )

        fig.update_layout(
            showlegend=False,
            plot_bgcolor="white",
            paper_bgcolor="white",
            font_color="#123D40",
            yaxis_title="Amount (PKR)",
            xaxis_title=""
        )

        st.plotly_chart(fig, width='stretch')

    with right:
        st.subheader("Emergency Fund")

        st.metric(
            "Savings Target",
            f"PKR {emergency_target:,}"
        )

        st.progress(progress)

        st.write(f"**{progress * 100:.1f}% completed**")

        remaining = max(emergency_target - savings, 0)

        st.write(f"Remaining: PKR {remaining:,}")

        if progress < 1:
            st.warning("Prioritize your emergency savings.")
        else:
            st.success("Emergency reserve target achieved.")

    st.divider()

    st.subheader("Your Next Financial Step")

    if investment_capacity == 0:
        st.warning(status)
    else:
        st.success(status)

# INVESTMENT READINESS PAGE
elif page == "Investment Readiness":

    st.header("Investment Readiness Engine")

    st.write("""
    FinFolio evaluates your financial capacity before
    encouraging you to consider investments.
    """)

    col1, col2, col3 = st.columns(3)

    col1.metric("Available Surplus", f"PKR {surplus:,}")
    col2.metric("Reserve Progress", f"{progress * 100:.1f}%")
    col3.metric(
        "Potential Investment Capacity",
        f"PKR {investment_capacity:,}"
    )

    st.subheader("Readiness Assessment")

    if investment_capacity == 0:
        st.warning(status)
        st.write("""
        Focus on maintaining positive cash flow and
        building sufficient emergency reserves before
        committing money to investments.
        """)
    else:
        st.success(status)
        st.write("""
        Your basic financial readiness checks are satisfied.
        Further assessment of your goals, risk tolerance,
        upcoming obligations and investment horizon is required.
        """)

    st.info("""
    This assessment uses a simplified educational rule.
    Potential investment capacity is an upper cash-flow limit,
    not a recommended investment amount.
    """)


# FINANCIAL DIGITAL TWIN
elif page == "Financial Digital Twin":

    st.header("Your Financial Digital Twin")

    st.write("""
    Explore your financial future and understand
    how today's decisions could affect your wealth.
    """)

    col1, col2, col3 = st.columns(3)

    years = col1.slider(
        "Projection Period (Years)", 1, 30, 5
    )

    annual_return = col2.slider(
        "Assumed Annual Investment Return (%)",
        -20, 25, 10
    )

    inflation = col3.slider(
        "Assumed Annual Inflation (%)",
        0, 30, 8
    )

    st.subheader("Financial Projection")

    if surplus < 0:
        st.warning(
            "Your monthly cash flow is negative. "
            "Resolve the deficit before projecting "
            "future savings and investments."
        )

    else:
        reserve_balance = float(savings)
        investment_balance = 0.0

        monthly_return = (
            (1 + annual_return / 100) ** (1 / 12) - 1
        )

        records = []

        for month in range(1, years * 12 + 1):

            # Build emergency reserves first
            reserve_gap = max(
                emergency_target - reserve_balance, 0
            )

            reserve_contribution = min(
                surplus, reserve_gap
            )

            reserve_balance += reserve_contribution

            # Simulate investing the remaining surplus
            contribution = surplus - reserve_contribution

            investment_balance = (
                investment_balance * (1 + monthly_return)
                + contribution
            )

            total = reserve_balance + investment_balance

            real_value = total / (
                (1 + inflation / 100) ** (month / 12)
            )

            records.append({
                "Year": month / 12,
                "Projected Wealth": total,
                "Inflation-Adjusted Wealth": real_value
            })

        projection = pd.DataFrame(records)

        a, b, c = st.columns(3)

        a.metric(
            "Projected Emergency Savings",
            f"PKR {reserve_balance:,.0f}"
        )

        b.metric(
            "Projected Investment Value",
            f"PKR {investment_balance:,.0f}"
        )

        c.metric(
            "Future Purchasing Power",
            f"PKR {real_value:,.0f}"
        )

        st.subheader("Your Future Wealth Journey")

        fig = px.line(
            projection,
            x="Year",
            y=[
                "Projected Wealth",
                "Inflation-Adjusted Wealth"
            ],
            color_discrete_sequence=[
                "#168578", "#E6A15C"
            ]
        )

        fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
            font_color="#123D40",
            yaxis_title="Wealth (PKR)",
            legend_title="Projection"
        )

        st.plotly_chart(fig, width="stretch")

        st.subheader("Detailed Financial Projection")

        st.dataframe(
            projection.iloc[11::12].round(0),
            width="stretch",
            hide_index=True
        )

    st.info("""
    This simulation assumes constant monthly cash flow,
    a fixed emergency reserve target and hypothetical
    investment returns. It excludes taxes and fees.
    Actual returns are uncertain, and investment suitability
    requires further assessment.
    """)


# LIFE-EVENT SIMULATOR
elif page == "Scenario Lab":

    st.header("Life-Event Simulator")

    st.write("""
    Life is unpredictable. Explore how changes in your
    income and expenses could affect your financial future.
    """)

    st.subheader("Design Your Scenario")

    col1, col2 = st.columns(2)

    income_change = col1.slider(
        "Change in Monthly Income (%)",
        -100, 50, -30
    )

    expense_change = col2.slider(
        "Increase in Monthly Expenses (%)",
        0, 50, 10
    )

    unexpected_expense = col1.number_input(
        "One-Time Emergency Expense (PKR)",
        min_value=0,
        value=20000,
        step=1000
    )

    duration = col2.slider(
        "Scenario Duration (Months)",
        1, 12, 6
    )

    # Calculate the new financial position
    new_income = income * (1 + income_change / 100)

    new_expenses = expenses * (1 + expense_change / 100)

    new_surplus = new_income - new_expenses - debt

    new_target = (
        new_expenses + debt
    ) * reserve_months

    st.divider()
    st.subheader("Financial Impact")

    a, b, c = st.columns(3)

    a.metric(
        "Adjusted Monthly Income",
        f"PKR {new_income:,.0f}",
        f"PKR {new_income - income:,.0f}"
    )

    b.metric(
        "Adjusted Monthly Expenses",
        f"PKR {new_expenses:,.0f}",
        f"PKR {new_expenses - expenses:,.0f}",
        delta_color="inverse"
    )

    c.metric(
        "Adjusted Monthly Surplus",
        f"PKR {new_surplus:,.0f}",
        f"PKR {new_surplus - surplus:,.0f}"
    )

    # Simulate emergency savings over time
    baseline = float(savings)
    stressed = float(savings)
    funding_gap = 0

    records = [{
        "Month": 0,
        "Normal Scenario": baseline,
        "Selected Scenario": stressed
    }]

    for month in range(1, duration + 1):

        baseline = max(baseline + surplus, 0)

        cash = stressed + new_surplus

        if month == 1:
            cash -= unexpected_expense

        funding_gap += max(-cash, 0)
        stressed = max(cash, 0)

        records.append({
            "Month": month,
            "Normal Scenario": baseline,
            "Selected Scenario": stressed
        })

    scenario_data = pd.DataFrame(records)

    st.subheader("Financial Resilience Comparison")

    fig = px.line(
        scenario_data,
        x="Month",
        y=["Normal Scenario", "Selected Scenario"],
        markers=True,
        color_discrete_sequence=[
            "#168578", "#D97757"
        ]
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#123D40",
        yaxis_title="Cash Savings (PKR)",
        legend_title="Financial Scenario"
    )

    st.plotly_chart(fig, width="stretch")

    a, b, c = st.columns(3)

    a.metric(
        "Remaining Cash Savings",
        f"PKR {stressed:,.0f}"
    )

    b.metric(
        "Revised Reserve Target",
        f"PKR {new_target:,.0f}"
    )

    c.metric(
        "Uncovered Funding Gap",
        f"PKR {funding_gap:,.0f}"
    )

    st.subheader("Financial Resilience Assessment")

    if funding_gap > 0:
        st.error("""
        Critical financial pressure: available cash
        savings cannot cover all simulated expenses.
        Prioritize essential expenses and review
        your financial commitments.
        """)

    elif new_surplus < 0:
        st.warning("""
        Financial pressure detected. Your monthly
        expenses exceed your adjusted income.
        Consider pausing new investment contributions.
        """)

    elif stressed < new_target:
        st.warning("""
        Your cash flow is manageable, but emergency
        reserves need further improvement.
        """)

    else:
        st.success("""
        Your simulated financial position remains
        stable under the selected scenario.
        """)

    st.info("""
    This educational simulation assumes the selected
    income and expense changes remain constant during
    the scenario. Positive cash flow is saved, deficits
    reduce cash reserves, and no investments are made.
    Actual life events may produce different outcomes.
    """)


# FINANCIAL GOAL PLANNER
elif page == "Goal Planner":

    st.header("Financial Goal Planner")

    st.write("""
    Turn your dreams into achievable financial goals.
    Create a savings plan based on your financial
    capacity, emergency reserves and future costs.
    """)

    st.subheader("Define Your Financial Goal")

    col1, col2 = st.columns(2)

    goal = col1.selectbox(
        "Select Your Goal",
        [
            "Higher Education",
            "Professional Certification",
            "Purchase a Car",
            "Purchase a House",
            "Travel Abroad",
            "Start a Business",
            "Other Financial Goal"
        ]
    )

    target = col2.number_input(
        "Goal Cost Today (PKR)",
        min_value=1000,
        value=120000,
        step=5000
    )

    goal_savings = col1.number_input(
        "Existing Savings for This Goal (PKR)",
        min_value=0,
        value=0,
        step=1000,
        help="Do not include your emergency savings."
    )

    deadline = col2.slider(
        "Time to Achieve Goal (Months)",
        1, 120, 12
    )

    inflation = st.slider(
        "Expected Annual Inflation (%)",
        0, 30, 8
    )

    # Calculate future goal cost
    future_cost = target * (
        (1 + inflation / 100) ** (deadline / 12)
    )

    amount_needed = max(future_cost - goal_savings, 0)

    required_monthly = amount_needed / deadline

    # Emergency reserves are prioritized
    reserve_balance = float(savings)
    goal_balance = float(goal_savings)

    records = [{
        "Month": 0,
        "Projected Goal Savings": goal_balance,
        "Goal Target": future_cost
    }]

    for month in range(1, deadline + 1):

        available = max(surplus, 0)

        reserve_gap = max(
            emergency_target - reserve_balance, 0
        )

        reserve_contribution = min(
            available, reserve_gap
        )

        reserve_balance += reserve_contribution

        available -= reserve_contribution

        goal_contribution = min(
            available,
            max(future_cost - goal_balance, 0)
        )

        goal_balance += goal_contribution

        records.append({
            "Month": month,
            "Projected Goal Savings": goal_balance,
            "Goal Target": future_cost
        })

    shortfall = max(future_cost - goal_balance, 0)

    goal_progress = min(goal_balance / future_cost, 1.0)

    st.divider()
    st.subheader("Your Personalized Goal Analysis")

    a, b, c = st.columns(3)

    a.metric(
        "Inflation-Adjusted Goal Cost",
        f"PKR {future_cost:,.0f}"
    )

    b.metric(
        "Required Average Monthly Savings",
        f"PKR {required_monthly:,.0f}"
    )

    c.metric(
        "Projected Goal Savings",
        f"PKR {goal_balance:,.0f}"
    )

    st.subheader(goal)

    st.progress(goal_progress)

    st.write(
        f"**Projected goal completion: "
        f"{goal_progress * 100:.1f}%**"
    )

    st.metric(
        "Projected Funding Shortfall",
        f"PKR {shortfall:,.0f}"
    )

    # Goal savings visualization
    goal_data = pd.DataFrame(records)

    fig = px.line(
        goal_data,
        x="Month",
        y=[
            "Projected Goal Savings",
            "Goal Target"
        ],
        color_discrete_sequence=[
            "#168578", "#E6A15C"
        ]
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#123D40",
        yaxis_title="Savings (PKR)",
        legend_title="Financial Goal"
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Your Financial Action Plan")

    if surplus <= 0:

        st.warning("""
        Your current cash flow does not support
        additional savings. Review your income
        and essential expenses first.
        """)

    elif shortfall < 0.01:

        st.success("""
        Your goal appears achievable within the
        selected timeframe under these assumptions.
        """)

    else:

        st.warning("""
        Your current savings capacity may not be
        sufficient to achieve this goal on time.
        Consider extending the deadline, increasing
        income or reducing non-essential expenses.
        """)

    st.info("""
    FinFolio prioritizes emergency reserves before
    allocating new savings towards your goal.

    This simulation considers one goal at a time,
    assumes constant monthly cash flow and excludes
    investment returns. Existing goal savings are
    assumed to remain available. Results are
    illustrative and not guaranteed.
    """)


# VIRTUAL INVESTMENT PORTFOLIO
elif page == "Virtual Portfolio":

    st.header("Virtual Investment Portfolio")

    st.write("""
    Learn how investments work without risking real money.
    Explore different portfolio strategies, hypothetical
    returns, diversification and potential market losses.
    """)

    st.info("Practice mode: All investments are simulated.")

    st.subheader("Build Your Virtual Portfolio")

    col1, col2 = st.columns(2)

    initial_amount = col1.number_input(
        "Initial Virtual Investment (PKR)",
        min_value=0,
        value=100000,
        step=5000
    )

    monthly_amount = col2.number_input(
        "Monthly Virtual Contribution (PKR)",
        min_value=0,
        value=5000,
        step=500
    )

    years = col1.slider(
        "Investment Duration (Years)",
        1, 30, 5
    )

    strategy = col2.selectbox(
        "Portfolio Strategy",
        ["Conservative", "Balanced", "Growth"]
    )

    # Educational portfolio allocations
    allocations = {
        "Conservative": [20, 50, 30],
        "Balanced": [50, 35, 15],
        "Growth": [80, 15, 5]
    }

    equity, fixed_income, cash = allocations[strategy]

    st.divider()
    st.subheader("Your Asset Allocation")

    allocation_data = pd.DataFrame({
        "Asset Class": [
            "Equity",
            "Fixed Income",
            "Cash"
        ],
        "Allocation": [
            equity,
            fixed_income,
            cash
        ]
    })

    left, right = st.columns([1, 1])

    with left:

        fig = px.pie(
            allocation_data,
            names="Asset Class",
            values="Allocation",
            hole=0.55,
            color_discrete_sequence=[
                "#168578",
                "#E6A15C",
                "#668F99"
            ]
        )

        fig.update_layout(
            paper_bgcolor="white",
            font_color="#123D40"
        )

        st.plotly_chart(fig, width="stretch")

    with right:

        st.metric("Equity Allocation", f"{equity}%")
        st.metric("Fixed Income Allocation", f"{fixed_income}%")
        st.metric("Cash Allocation", f"{cash}%")

    st.subheader("Investment Return Assumptions")

    with st.expander("Adjust hypothetical annual returns"):

        equity_return = st.slider(
            "Equity Return (%)",
            -20, 25, 10
        )

        fixed_return = st.slider(
            "Fixed Income Return (%)",
            -10, 20, 6
        )

        cash_return = st.slider(
            "Cash Return (%)",
            0, 15, 0
        )

    # Monthly return calculations
    equity_rate = (
        (1 + equity_return / 100) ** (1 / 12) - 1
    )

    fixed_rate = (
        (1 + fixed_return / 100) ** (1 / 12) - 1
    )

    cash_rate = (
        (1 + cash_return / 100) ** (1 / 12) - 1
    )

    # Initial asset balances
    equity_value = initial_amount * equity / 100

    fixed_value = initial_amount * fixed_income / 100

    cash_value = initial_amount * cash / 100

    records = [{
        "Year": 0,
        "Portfolio Value": initial_amount,
        "Total Contributions": initial_amount
    }]

    # Simulate monthly investment growth
    for month in range(1, years * 12 + 1):

        equity_value = (
            equity_value * (1 + equity_rate)
            + monthly_amount * equity / 100
        )

        fixed_value = (
            fixed_value * (1 + fixed_rate)
            + monthly_amount * fixed_income / 100
        )

        cash_value = (
            cash_value * (1 + cash_rate)
            + monthly_amount * cash / 100
        )

        portfolio_value = (
            equity_value + fixed_value + cash_value
        )

        total_contributions = (
            initial_amount + monthly_amount * month
        )

        records.append({
            "Year": month / 12,
            "Portfolio Value": portfolio_value,
            "Total Contributions": total_contributions
        })

    investment_gain = (
        portfolio_value - total_contributions
    )

    st.divider()
    st.subheader("Projected Portfolio Performance")

    a, b, c = st.columns(3)

    a.metric(
        "Total Contributions",
        f"PKR {total_contributions:,.0f}"
    )

    b.metric(
        "Projected Portfolio Value",
        f"PKR {portfolio_value:,.0f}"
    )

    c.metric(
        "Simulated Gain or Loss",
        f"PKR {investment_gain:,.0f}"
    )

    portfolio_data = pd.DataFrame(records)

    fig = px.line(
        portfolio_data,
        x="Year",
        y=[
            "Portfolio Value",
            "Total Contributions"
        ],
        color_discrete_sequence=[
            "#168578",
            "#E6A15C"
        ]
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#123D40",
        yaxis_title="Portfolio Value (PKR)",
        legend_title=""
    )

    st.plotly_chart(fig, width="stretch")

    # MARKET STRESS TEST
    st.divider()
    st.subheader("Market Crash Simulator")

    st.write("""
    Test how your virtual portfolio might respond
    to a sudden market decline at the end of
    the projection period.
    """)

    market_decline = st.slider(
        "Simulated Equity Market Decline (%)",
        0, 60, 30
    )

    stressed_value = (
        equity_value * (1 - market_decline / 100)
        + fixed_value * 0.95
        + cash_value
    )

    potential_loss = portfolio_value - stressed_value

    a, b, c = st.columns(3)

    a.metric(
        "Before Market Shock",
        f"PKR {portfolio_value:,.0f}"
    )

    b.metric(
        "After Market Shock",
        f"PKR {stressed_value:,.0f}"
    )

    c.metric(
        "Simulated Loss",
        f"PKR {potential_loss:,.0f}"
    )

    st.caption("""
    Stress test assumptions: equity falls by the selected
    percentage, fixed income falls by 5%, and cash remains
    unchanged.
    """)

    st.subheader("Your Investment Readiness")

    if investment_capacity == 0:

        st.warning("""
        Your current financial profile does not meet
        FinFolio's basic investment readiness rules.
        Continue practising with virtual money while
        improving your financial stability.
        """)

    elif monthly_amount > investment_capacity:

        st.warning("""
        Your virtual monthly contribution exceeds
        your current cash-flow capacity.
        Review affordability before considering
        any real investment.
        """)

    else:

        st.success("""
        Your virtual monthly contribution is within
        your current cash-flow limit. Further risk
        and suitability assessment would still be
        required before real investing.
        """)

    st.info("""
    All allocations and returns are hypothetical
    educational examples, not investment recommendations.
    The simulation excludes taxes, fees and inflation
    and assumes no portfolio rebalancing.
    Actual investments may lose value.
    """)


# AI FINANCIAL CO-PILOT
elif page == "FinFolio AI":

    import requests

    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #103A3D, #168578);
        padding: 35px;
        border-radius: 18px;
        text-align: center;
        color: white;
    ">
        <h1 style="color: white; font-size: 42px;">
            FinFolio AI
        </h1>
        <p style="font-size: 20px;">
            Your Intelligent Financial Companion
        </p>
        <p>
            Understand your money. Explore your future.
            Make informed decisions.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.subheader("Your Financial Context")

    a, b, c = st.columns(3)

    a.metric(
        "Monthly Surplus",
        f"PKR {surplus:,}"
    )

    b.metric(
        "Emergency Fund Progress",
        f"{progress * 100:.1f}%"
    )

    c.metric(
        "Potential Investment Capacity",
        f"PKR {investment_capacity:,}"
    )

    st.info(status)

    # Calculate useful financial indicators
    reserve_gap = max(emergency_target - savings, 0)

    if surplus > 0:
        savings_rate = surplus / income * 100
        months_to_target = reserve_gap / surplus
    else:
        savings_rate = 0
        months_to_target = None

    # Select assistant mode
    mode = st.radio(
        "Choose Assistant Mode",
        [
            "Smart Guidance - No API Required",
            "Live AI - Powered by Gemini"
        ],
        horizontal=True
    )

    # RULE-BASED GUIDANCE MODE
    if mode == "Smart Guidance - No API Required":

        st.caption(
            "This mode uses financial rules, "
            "not generative artificial intelligence."
        )

        topic = st.selectbox(
            "What would you like to understand?",
            [
                "Analyze my financial health",
                "Can I afford to invest?",
                "How can I build emergency savings?",
                "What if my income falls?",
                "Explain investment diversification"
            ]
        )

        if st.button(
            "Analyze My Finances",
            key="smart_guidance"
        ):

            with st.chat_message("assistant"):

                if topic == "Analyze my financial health":

                    st.write(
                        f"Your monthly surplus is "
                        f"PKR {surplus:,}."
                    )

                    st.write(
                        f"Your positive cash-flow rate is "
                        f"{savings_rate:.1f}%."
                    )

                    st.write(
                        f"Your emergency fund is "
                        f"{progress * 100:.1f}% complete."
                    )

                    st.write(f"**Next step:** {status}.")

                elif topic == "Can I afford to invest?":

                    if investment_capacity == 0:

                        st.warning(status)

                        st.write(
                            "Your current profile does not "
                            "meet our basic investment "
                            "readiness rules."
                        )

                    else:

                        st.write(
                            f"Your maximum current cash-flow "
                            f"capacity is PKR "
                            f"{investment_capacity:,} "
                            f"per month."
                        )

                        st.write(
                            "This is not a recommended "
                            "investment amount. Consider "
                            "financial goals and risk first."
                        )

                elif topic == "How can I build emergency savings?":

                    st.write(
                        f"Your reserve target is "
                        f"PKR {emergency_target:,}."
                    )

                    st.write(
                        f"Your remaining reserve gap is "
                        f"PKR {reserve_gap:,}."
                    )

                    if reserve_gap == 0:

                        st.success(
                            "Your selected reserve target "
                            "has already been achieved."
                        )

                    elif months_to_target is not None:

                        st.write(
                            f"If you allocate your full "
                            f"monthly surplus to reserves, "
                            f"you could reach your target "
                            f"in approximately "
                            f"{months_to_target:.1f} months."
                        )

                    else:

                        st.warning(
                            "Improve your cash flow before "
                            "planning additional savings."
                        )

                elif topic == "What if my income falls?":

                    reduced_income = income * 0.70

                    revised_surplus = (
                        reduced_income - expenses - debt
                    )

                    st.write(
                        "Assuming a 30% income reduction:"
                    )

                    st.metric(
                        "Revised Monthly Surplus",
                        f"PKR {revised_surplus:,.0f}"
                    )

                    st.write(
                        "Visit Scenario Lab to explore "
                        "this situation in greater detail."
                    )

                else:

                    st.write("""
                    Diversification means spreading money
                    across different investments rather
                    than relying on a single asset.

                    It can reduce concentration risk,
                    although it cannot eliminate
                    investment losses.

                    Visit Virtual Portfolio to practise
                    different asset allocations.
                    """)

    # REAL GENERATIVE AI MODE
    else:

        st.subheader("Chat with FinFolio AI")

        st.caption(
            "Enter your own Gemini API key to enable "
            "live AI. The key is not saved to a file."
        )

        import os
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            try:
                api_key = st.secrets["GEMINI_API_KEY"]
            except Exception:
                api_key = ""

        language = st.selectbox(
            "Response Language",
            ["English", "Urdu", "Roman Urdu"]
        )

        question = st.text_area(
            "Ask your financial question",
            placeholder="Can I afford to invest PKR 5,000 monthly?",
            max_chars=1000
        )

        consent = st.checkbox(
            "I understand that my fictional financial "
            "profile and question will be sent to Google's "
            "Gemini API. I will not enter real personal data."
        )

        if st.button(
            "Ask FinFolio AI",
            key="live_ai"
        ):

            if not api_key.strip():

                st.warning("Please enter a Gemini API key.")

            elif not question.strip():

                st.warning("Please enter a question.")

            elif not consent:

                st.warning(
                    "Please confirm your consent first."
                )

            else:

                # Provide verified financial context
                prompt = f"""
                You are FinFolio AI, an educational
                financial assistant for Pakistani students
                and young professionals.

                Respond in {language} using simple language.

                This is fictional financial information:

                Monthly income: PKR {income}
                Monthly expenses: PKR {expenses}
                Monthly debt payments: PKR {debt}
                Emergency savings: PKR {savings}
                Monthly surplus: PKR {surplus}
                Emergency target: PKR {emergency_target}
                Remaining reserve gap: PKR {reserve_gap}
                Potential investment capacity:
                PKR {investment_capacity}
                Readiness status: {status}

                Use these calculated figures accurately.
                Do not invent financial information.
                Do not override the readiness assessment. Explain that readiness rules are educational assumptions, not official suitability decisions. Never imply that meeting the reserve target eliminates investment risk.
                Do not recommend specific securities
                or promise investment returns.

                Explain assumptions and uncertainty.
                Give practical educational guidance.
                If information is missing, say so.
                Keep the response under 250 words.

                User question: {question}
                """

                with st.chat_message("user"):
                    st.write(question)

                with st.spinner(
                    "FinFolio AI is analyzing your question..."
                ):

                    try:

                        response = requests.post(
                            "https://generativelanguage.googleapis.com/v1beta/interactions",
                            headers={
                                "x-goog-api-key": api_key.strip(),
                                "Content-Type": "application/json"
                            },
                            json={
                                "model": "gemini-3.5-flash-lite",
                                "input": prompt,
                                "store": False
                            },
                            timeout=60
                        )

                        if response.status_code == 200:

                            result = response.json()

                            answer = ""

                            for step in result.get("steps", []):

                                if step.get("type") == "model_output":

                                    for item in step.get(
                                        "content", []
                                    ):

                                        if item.get("type") == "text":

                                            answer += item.get(
                                                "text", ""
                                            )

                            with st.chat_message("assistant"):

                                if answer.strip():

                                    st.markdown(answer)

                                else:

                                    st.warning(
                                        "No text response received."
                                    )

                        else:

                            st.warning(
                                f"AI service returned status "
                                f"{response.status_code}. "
                                f"Check your API key, model access "
                                f"and usage limits."
                            )

                    except requests.exceptions.RequestException:

                        st.warning(
                            "AI is temporarily unavailable. "
                            "Please try again or use "
                            "Smart Guidance mode."
                        )

    st.divider()

    st.caption(
        "FinFolio AI provides educational explanations. "
        "AI can make mistakes. Verified financial "
        "calculations and suitability controls remain "
        "separate from AI-generated responses."
    )


# REVENUE AND BUSINESS SIMULATOR
elif page == "Business Analytics":

    import math

    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #103A3D, #168578);
        padding: 35px;
        border-radius: 18px;
        text-align: center;
        color: white;
    ">
        <h1 style="color: white; font-size: 42px;">
            FinFolio Business Intelligence
        </h1>
        <p style="font-size: 20px;">
            Revenue, Profitability & Growth
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.write("""
    Explore FinFolio's proposed freemium business model.
    Adjust customer acquisition, subscription prices,
    institutional partnerships and AI operating costs
    to evaluate financial sustainability.
    """)

    st.subheader("Our Business Model")

    a, b, c = st.columns(3)

    with a:
        st.metric("Free Plan", "PKR 0")
        st.write("Basic financial planning and education.")

    with b:
        st.metric("Premium Plan", "PKR 299")
        st.write("Advanced simulations and expanded AI access.")

    with c:
        st.metric("University Plan", "PKR 120,000")
        st.write("Annual institutional access and workshops.")

    st.divider()
    st.subheader("Revenue Simulation Inputs")

    col1, col2, col3 = st.columns(3)

    users = col1.number_input(
        "Monthly Active Users",
        min_value=0,
        max_value=1000000,
        value=1000,
        step=100
    )

    conversion = col2.slider(
        "Premium Conversion Rate (%)",
        0, 100, 20
    )

    premium_price = col3.number_input(
        "Monthly Subscription Price (PKR)",
        min_value=0,
        value=299,
        step=50
    )

    universities = col1.number_input(
        "University Contracts",
        min_value=0,
        value=2,
        step=1
    )

    university_price = col2.number_input(
        "Annual University Fee (PKR)",
        min_value=0,
        value=120000,
        step=10000
    )

    st.subheader("Operating Cost Assumptions")

    a, b, c = st.columns(3)

    platform_cost = a.number_input(
        "Platform Cost per User (PKR)",
        min_value=0,
        value=20,
        step=5
    )

    ai_cost = b.number_input(
        "AI Cost per User (PKR)",
        min_value=0,
        value=15,
        step=5
    )

    fixed_cost = c.number_input(
        "Monthly Fixed Costs (PKR)",
        min_value=0,
        value=100000,
        step=10000
    )

    # Calculate revenue
    premium_users = users * conversion / 100

    premium_revenue = premium_users * premium_price

    institutional_revenue = (
        universities * university_price / 12
    )

    total_revenue = (
        premium_revenue + institutional_revenue
    )

    # Calculate operating expenses
    variable_cost_per_user = platform_cost + ai_cost

    total_platform_cost = users * platform_cost

    total_ai_cost = users * ai_cost

    variable_costs = users * variable_cost_per_user

    total_costs = variable_costs + fixed_cost

    profit = total_revenue - total_costs

    # Financial performance indicators
    if total_revenue > 0:
        profit_margin = profit / total_revenue * 100
    else:
        profit_margin = 0

    if users > 0:
        revenue_per_user = total_revenue / users
    else:
        revenue_per_user = 0

    contribution_per_user = (
        premium_price * conversion / 100
        - variable_cost_per_user
    )

    # Break-even calculation
    if contribution_per_user > 0:

        break_even = math.ceil(
            max(fixed_cost - institutional_revenue, 0)
            / contribution_per_user
        )

    else:

        break_even = None

    st.divider()
    st.subheader("Monthly Business Performance")

    a, b, c, d = st.columns(4)

    a.metric(
        "Total Revenue",
        f"PKR {total_revenue:,.0f}"
    )

    b.metric(
        "Operating Costs",
        f"PKR {total_costs:,.0f}"
    )

    c.metric(
        "Operating Profit / Loss",
        f"PKR {profit:,.0f}"
    )

    d.metric(
        "Profit Margin",
        f"{profit_margin:.1f}%"
        if total_revenue > 0 else "N/A"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Expected Premium Subscribers",
        f"{premium_users:,.1f}"
    )

    b.metric(
        "Revenue per Active User",
        f"PKR {revenue_per_user:,.2f}"
    )

    c.metric(
        "Annualized Operating Result",
        f"PKR {profit * 12:,.0f}"
    )

    if profit > 0:
        st.success(
            "FinFolio is profitable under these assumptions."
        )

    elif profit == 0:
        st.success("FinFolio is operating at break-even.")

    else:
        st.warning(
            "FinFolio is operating at a loss "
            "under these assumptions."
        )

    # Revenue and expense breakdown
    st.divider()
    st.subheader("Revenue and Cost Breakdown")

    revenue_data = pd.DataFrame({
        "Category": [
            "Premium Subscriptions",
            "University Contracts",
            "Platform Costs",
            "AI Costs",
            "Fixed Costs"
        ],
        "Amount (PKR)": [
            premium_revenue,
            institutional_revenue,
            total_platform_cost,
            total_ai_cost,
            fixed_cost
        ],
        "Type": [
            "Revenue",
            "Revenue",
            "Expense",
            "Expense",
            "Expense"
        ]
    })

    fig = px.bar(
        revenue_data,
        x="Category",
        y="Amount (PKR)",
        color="Type",
        text_auto=".3s",
        color_discrete_map={
            "Revenue": "#168578",
            "Expense": "#D97757"
        }
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#123D40",
        xaxis_title="",
        legend_title=""
    )

    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        revenue_data.round(2),
        width="stretch",
        hide_index=True
    )

    # Break-even analysis
    st.divider()
    st.subheader("Break-Even Analysis")

    if break_even is not None:

        st.metric(
            "Estimated Active Users Needed",
            f"{break_even:,}"
        )

        remaining_users = max(break_even - users, 0)

        st.write(
            f"Additional users needed: "
            f"**{remaining_users:,}**"
        )

        st.write(
            f"Contribution from each additional user: "
            f"**PKR {contribution_per_user:,.2f}**"
        )

    elif institutional_revenue >= fixed_cost:

        st.info("""
        University revenue currently covers fixed costs,
        but additional users do not generate positive
        incremental contribution under these assumptions.
        """)

    else:

        st.warning("""
        Increasing the number of users alone cannot
        achieve break-even because expected subscription
        revenue per user does not exceed variable cost.
        Review pricing, conversion rates or AI costs.
        """)

    # Calculate business growth projections
    chart_limit = max(
        5000,
        users * 2,
        int((break_even or 0) * 1.2)
    )

    growth_records = []

    for point in range(51):

        n = chart_limit * point / 50

        projected_revenue = (
            n * conversion / 100 * premium_price
            + institutional_revenue
        )

        projected_cost = (
            n * variable_cost_per_user
            + fixed_cost
        )

        growth_records.append({
            "Active Users": n,
            "Monthly Revenue": projected_revenue,
            "Monthly Costs": projected_cost
        })

    growth_data = pd.DataFrame(growth_records)

    fig = px.line(
        growth_data,
        x="Active Users",
        y=["Monthly Revenue", "Monthly Costs"],
        color_discrete_sequence=[
            "#168578",
            "#D97757"
        ]
    )

    if break_even is not None:
        fig.add_vline(
            x=break_even,
            line_dash="dash",
            line_color="#123D40",
            annotation_text="Estimated break-even"
        )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#123D40",
        yaxis_title="Monthly Amount (PKR)",
        legend_title=""
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Business Sustainability")

    st.write("""
    FinFolio earns money through subscriptions and
    institutional partnerships rather than encouraging
    unnecessary investment transactions.

    This aligns the business model with its mission
    of improving long-term financial well-being.
    """)

    st.info("""
    These default assumptions are based on Assignment 3.
    All results are illustrative. Subscriber counts are
    expected values based on conversion assumptions.
    Break-even assumes constant pricing, conversion,
    university contracts and operating costs.

    Taxes, initial development costs and changes in
    customer retention are excluded. Actual AI costs
    and commercial demand require further validation.
    """)

# FOOTER AND DISCLAIMER
st.divider()

st.caption(
    "FinFolio | Financial Innovation and Technology | Assignment 4"
)

st.caption(
    "Disclaimer: This is an educational prototype using simulated "
    "financial information. It does not provide professional "
    "financial or investment advice."
)

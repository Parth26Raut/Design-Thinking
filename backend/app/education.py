"""First-party learning content. Answer index belongs on the server."""

QUESTIONS = [
    (
        "A long call expires below its strike. What remains at settlement?",
        ["Zero intrinsic value", "The original premium", "A shareholding"],
        0,
    ),
    (
        "For a long put before costs, break-even equals…",
        ["Strike plus premium", "Strike minus premium", "Premium times lot size"],
        1,
    ),
    (
        "What bounds the loss on an uncovered short call?",
        [
            "Premium received",
            "The initial margin deposit",
            "There is no finite upper bound",
        ],
        2,
    ),
    (
        "One lot has 65 units. A premium of ₹100 costs how much before fees?",
        ["₹65", "₹6,500", "₹100"],
        1,
    ),
    (
        "Which Greek measures the change in delta as spot moves?",
        ["Gamma", "Rho", "Theta"],
        0,
    ),
    (
        "A negative theta on a bought option describes…",
        [
            "A guaranteed daily loss",
            "Sensitivity to passing time, all else equal",
            "A prediction of spot direction",
        ],
        1,
    ),
    (
        "A long option can lose value after favourable news if…",
        ["Implied volatility falls enough", "Volume is high", "The strike stays fixed"],
        0,
    ),
    (
        "A very wide spread most directly increases…",
        ["The contract lot size", "Open interest", "The cost of entering or exiting"],
        2,
    ),
    (
        "What does open interest count?",
        ["All orders submitted", "Outstanding contracts", "Today's trades"],
        1,
    ),
    (
        "Large turnover with flat open interest establishes…",
        [
            "Proven wash trading",
            "A screening signal needing more evidence",
            "An expiry date change",
        ],
        1,
    ),
    (
        "A depth imbalance can disappear because…",
        [
            "Displayed orders can be cancelled",
            "All bids are trades",
            "Volatility is constant",
        ],
        0,
    ),
    (
        "Max pain in a sampled chain is…",
        [
            "A guaranteed settlement price",
            "A market-maker instruction",
            "The strike minimising aggregate observed intrinsic payout",
        ],
        2,
    ),
    (
        "A 20-period z-score compares an observation with…",
        [
            "The preceding window's mean and dispersion",
            "The best possible fill",
            "The annual interest rate",
        ],
        0,
    ),
    (
        "Which input belongs in a loss budget?",
        [
            "The best screenshot seen online",
            "The largest premium available",
            "Disposable capital and affordable downside",
        ],
        2,
    ),
    (
        "A friend shares a large options win. What information is missing?",
        [
            "The logo of the broker",
            "The complete distribution including losses and costs",
            "The font of the screenshot",
        ],
        1,
    ),
    (
        "Which action interrupts revenge trading?",
        [
            "Double the lot count",
            "Pause and revisit the written loss limit",
            "Remove the exit plan",
        ],
        1,
    ),
    (
        "A simulated feed is suitable for…",
        [
            "Validating a broker's current LTP",
            "Proving market misconduct",
            "Rehearsing scenarios and testing software",
        ],
        2,
    ),
    ("A loss of ₹7,500 on ₹1,50,000 capital represents…", ["5%", "0.5%", "50%"], 0),
    (
        "Which assumption belongs to basic Black–Scholes?",
        [
            "Constant volatility over the horizon",
            "Guaranteed fills",
            "Perfect prediction of returns",
        ],
        0,
    ),
    (
        "An average treatment effect estimated from randomised groups measures…",
        [
            "Every individual's gain",
            "The difference in group mean outcomes",
            "An option's fair value",
        ],
        1,
    ),
    (
        "Why track research participants who do not finish?",
        [
            "Attrition can bias the measured effect",
            "Missing results count as perfect scores",
            "It guarantees significance",
        ],
        0,
    ),
]
BEHAVIOUR = [
    (
        "FOMO",
        "Would you feel you missed your chance if you waited ten minutes?",
        "Set a ten-minute pause and write down what would invalidate the idea.",
    ),
    (
        "Social tip",
        "Is a creator or messaging group your main source for this idea?",
        "Check the contract and the downside independently.",
    ),
    (
        "Revenge",
        "Are you trying to recover a recent loss today?",
        "Separate today's decision from the previous result.",
    ),
    (
        "Screenshot",
        "Did a profit screenshot shape the return you expect?",
        "Ask what losing trades and costs the screenshot leaves out.",
    ),
    (
        "Essential funds",
        "Would a full loss affect rent, fees or essential expenses?",
        "Ring-fence essential expenses before modelling a position.",
    ),
    (
        "Size drift",
        "Have you increased lot count beyond your original plan?",
        "Recalculate the rupee loss for the actual quantity.",
    ),
    (
        "Exit uncertainty",
        "Would you struggle to explain when you would stop?",
        "Write a loss limit that you can check in rupees.",
    ),
    (
        "Peer pressure",
        "Would you change your decision if your peers could not see it?",
        "Review the thesis privately before deciding.",
    ),
]
LESSONS = [
    (
        "Price the downside",
        "A buyer pays premium × units plus costs. At expiry a worthless option returns zero intrinsic value. An uncovered short call can lose more than the margin deposited.",
    ),
    (
        "Read a quote",
        "A spread is an immediate friction. Volume counts trades, while OI counts open contracts. Neither a spike nor an imbalance establishes misconduct.",
    ),
    (
        "Separate time and volatility",
        "Theta isolates time decay. Vega isolates sensitivity to IV. A favourable spot move can be offset by an IV drop.",
    ),
    (
        "Keep a decision record",
        "Record the loss budget before looking at payoff upside. A screenshot cannot tell you the complete distribution of gains and losses.",
    ),
    (
        "Interpret evidence",
        "A z-score compares against a rolling window. A research effect compares group averages. Short windows, selection and attrition can all change the result.",
    ),
]

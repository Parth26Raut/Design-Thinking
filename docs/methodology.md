# Methodology and model card

RISKWISE reports rupee outcomes and the observations behind each flag. The two scores answer different questions. A **position score** measures exposure against ten declared educational thresholds. A **surveillance score** counts anomaly families present on the selected tape. Neither score is a probability. They remain separate in the Trade Lab.

## 1. Contract and settlement

An index option is modelled as one European cash-settled leg held from entry to expiry. Let S₀ be the entry spot, S ≥ 0 the settlement spot, K the strike, P the quoted entry premium per unit, Q = lots × lot size, and d = +1 for a long position or −1 for a short position.

| Leg | Gross expiry P&L | Frictionless break-even | Gross maximum loss |
| --- | --- | --- | --- |
| Long call | Q[max(S−K,0)−P] | K+P | QP |
| Short call | Q[P−max(S−K,0)] | K+P | Unbounded |
| Long put | Q[max(K−S,0)−P] | K−P, if reachable | QP |
| Short put | Q[P−max(K−S,0)] | K−P, if reachable | max(0,Q(K−P)) |

For example, a hypothetical long 24,500 CE at ₹115 with 65 units costs ₹7,475 in premium. At settlement of 24,500, its gross loss is ₹7,475. At 24,700 its intrinsic value is ₹13,000, so the gross profit is ₹5,525. Platform values then include the costs below. Contract sizes in synthetic examples are assumptions. A broker’s dated instrument master determines the listed lot size and expiry in live mode.

### Costs and exact model break-even

Let V=QP, B=brokerage, E=exchange fraction, F=SEBI fraction, G=GST fraction, A=buy stamp fraction, H=sell STT fraction, X=exercise STT fraction and u=entry slippage in rupees per unit. The constant entry cost is

```text
C₀ = B + VE + VF + G(B + VE + VF) + Q u
     + (VA for long positions, VH for short positions).
I(S) = max(S−K,0) for calls or max(K−S,0) for puts.
C(S) = C₀ + XQI(S) for a long option, or C₀ for a short option.
Net P&L = dQ[I(S)−P] − C(S).
```

Required intrinsic value at break-even is (QP+C₀)/(Q(1−X)) for buyers and P−C₀/Q for writers. Add this amount to K for calls or subtract it for puts. Reject a negative required intrinsic value or a negative terminal spot. At a zero required intrinsic value, the kink is reported as a representative boundary. The curve explicitly includes the kink and reachable break-even. Finite limits use both S=0 and S=K. The unbounded call tail is represented as JSON null. Maximum loss and maximum gain are separately floored at zero.

| Editable default | Value | Applied to |
| --- | --- | --- |
| Brokerage | ₹20 | One entry order |
| Exchange | NSE 0.03553%, BSE 0.0325% | Entry premium turnover |
| SEBI fee | ₹10 per crore | Entry premium turnover |
| GST | 18% | Brokerage + exchange + SEBI fees |
| Stamp duty | 0.003% | Buy premium turnover |
| Sell STT | 0.15% | Short opening premium |
| Exercise STT | 0.15% | Exercised long intrinsic settlement value |
| Entry slippage | ₹0.10/unit | All legs |

These are illustrative charges for the specified settlement path, before broker-specific rounding. No discretionary exit order or closing brokerage is assumed. Early liquidation, physical delivery, account-specific charges, collateral/margin calls and funding are outside this model. Published STT rates changed on 1 April 2026. Verify current rates against the applicable exchange and broker. [NSE STT circular](https://nsearchives.nseindia.com/content/circulars/FATAX73524.pdf) · [Published fee schedule](https://zerodha.com/charges/)

The five stress rows set S = S₀(1+m) for m in −10%, −5%, 0%, +5%, +10%. These outcomes have no assigned probabilities. The dashboard separately draws 1,200 reproducible terminal outcomes using a fixed random seed and geometric Brownian motion under the model drift r−q. The histogram is conditional on the last position’s assumptions. It is unsuitable as an empirical forecast of win probability.

## 2. Black–Scholes and Greeks

T=calendar days/365, σ=annual IV as a decimal, r and q are continuously compounded risk-free rate and dividend yield. N is the standard normal CDF and φ its density. Let a=exp(−qT), b=exp(−rT), and h=+1 for calls, −1 for puts.

```text
d₁ = [ln(S₀/K) + (r−q+σ²/2)T] / (σ√T)
d₂ = d₁ − σ√T
Price = h [S₀ a N(hd₁) − K b N(hd₂)]
Delta = h a N(hd₁)
Gamma = a φ(d₁) / (S₀ σ √T)
Theta/day = [−S₀ a φ(d₁)σ/(2√T) + h(q S₀ a N(hd₁) − r K b N(hd₂))] / 365
Vega/1 vol point = S₀ a φ(d₁) √T / 100
Rho/1 rate point = h K T b N(hd₂) / 100
Parity residual = Call − Put − (S₀ a − K b)
```

Sensitivities describe one long option unit. Multiply by dQ for the position response. At T=0 the pricer returns intrinsic value and unavailable sensitivities. Broker IV is inverted from the observed premium where a model root exists, with r=6.5% and q=0. Public quoted IV is converted from percent to a decimal. Spread noise, jumps, volatility smiles, changing carry and discrete market ticks limit interpretation.

## 3. Ten pre-trade rules

Each satisfied rule adds its full weight. Missing capital/limit information earns the missing-info weight once, while the unavailable individual comparison is skipped.

| Weight | Condition |
| ---: | --- |
| 12 | Maximum loss is unbounded or exceeds ₹25,000. |
| 16 | Declared capital exists and loss is unbounded or exceeds 5% of capital. |
| 16 | Declared loss limit exists and the maximum loss exceeds it or is unbounded. |
| 8 | Worst loss across the ±10% spot band exceeds twice its available positive gain, including the kink when within the band. |
| 8 | At most three days remain and strike is within 2% of spot. |
| 8 | Five times absolute unit vega per vol point exceeds 10% of the premium. |
| 14 | Uncovered short call. |
| 6 | Estimated charges at unchanged spot exceed 3% of entry premium turnover. |
| 6 | Capital or personal loss limit is absent. |
| 6 | One or more of the eight decision-check triggers is present. |

Scores 0–24 are Low, 25–49 Moderate, 50–74 High, and 75–100 Severe. Thresholds and interactions are explicit design choices. Several rules can describe the same exposure. The tool has no empirically calibrated prediction of personal suitability.

## 4. Market surveillance

Use observation time in IST throughout. A 20-observation z-score uses the **preceding** 20 values and sample standard deviation with denominator 19. A zero-variance or incomplete baseline yields unavailable evidence. Occurrence time is the first valid confirmation for a reversal. Volume reported by an index may be zero because an index is a calculated level.

| Family | Evidence required | Weight |
| --- | --- | ---: |
| Spike then reversal | Volume and log-return z-scores each >2.5, followed within three bars by a close at or below the midpoint of the pre-spike and spike closes. | 25 |
| Expiry wick / pinning deviation | Actual chain expiry matches the intraday bar date. Largest upper/lower wick divided by max(body, 0.005% of close) >3 within 0.05% of a round strike or sampled high-OI wall. Alternatively absolute deviation from sampled max pain exceeds 1%. | 20 |
| Turnover / OI divergence | Same-contract interval volume rate z >2.5, with absolute change in OI ≤1% of observed interval volume (minimum volume denominator 1). | 20 |
| Spread or depth imbalance | More than 2% OTM and (ask−bid)/mid >2%, or absolute depth imbalance >0.8 with a change >0.5 since the preceding observation. | 20 |
| IV inflation | Contract IV exceeds 1.5 times realised volatility calculated from 20 completed daily close-to-close log returns. | 15 |

Depth imbalance = (Σ bid quantity − Σ ask quantity)/(Σ bid quantity + Σ ask quantity) across up to five levels. Missing or empty books provide no imbalance signal. Max pain is the observed strike that minimises the sum over sampled contracts of OI × intrinsic value. It uses a common multiplier for the expiry and gives a sampled estimate. Approximate round grids are 50 points for NIFTY and 100 for the other indices. The listed expiry drives the detector, including monthly contracts and holiday-shifted expiries. No assumed weekday schedule selects an expiry.

RV = std(log(Cₜ/Cₜ₋₁), ddof=1) × √252 over 20 returns. The current incomplete day is excluded. An elevated ratio can accompany an anticipated announcement, but the tool has no event calendar. It cannot establish why a premium is rich or whether volatility will fall.

Each active family counts once across the latest three chart bars. Zero is Normal, 1–39 Watchlist, 40–69 Elevated Anomaly and 70–100 High Manipulation Risk. The feed returns the last 400 alerts and up to 100 active examples; the score uses all qualifying families before display truncation. The Trade Lab narrows option evidence by exact strike and option type. Underlying-wide reversal and expiry evidence remain relevant to the position.

### Timing, missing evidence and replay

- The spot, contract quote, OHLCV series and option chain can come from different sources. The modelling quote follows the synthetic replay when only simulated contracts are available. The radar checks that option and price observations belong to the same source category (observed versus simulated), calendar date and compatible bar window.
- Broker and exchange option-volume fields can be cumulative. Delta volume across successive observations is normalised to a per-minute rate for z-scoring. Actual interval volume is used for the OI comparison. Repeated timestamps are ignored. A negative reset, gap over four minutes or session change breaks the volume baseline.
- Broker histories provide spot OHLCV. Past order books are available only through captures made while the collector was running. Up to 120 recent in-memory snapshots per contract support detection. The most recent 96 distinct full radar captures per index/interval are retained in SQLite, compressed for replay. The offline tape includes deliberately planted anomalies.
- Replays restore the original bars, evidence, labels and chain as captured. Historic screening on bars can locate confirmed reversals. The latest sampled options cannot reconstruct arbitrary historical books. The UI reports missing coverage instead of inventing past OI, depth or IV. Missing data may produce a low score even during unusual markets.
- Public-chain permission, access and field availability vary by source. If no reliable lot size is supplied, enter a verified contract size. Option depth applies to a traded derivative. Index spot itself may never have a tradeable book. A thin spread, an expired option or a failed statistical baseline is not evidence of intent.

[SmartAPI market and historical API](https://smartapi.angelone.in/docs) · [Official Python SDK](https://github.com/angel-one/smartapi-python) · [Exchange derivatives resources compiled by SEBI](https://www.sebi.gov.in/curation/equity_derivatives.html) · [yfinance documentation](https://ranaroussi.github.io/yfinance/)

## 5. Learning and research

The eight-question reflection records self-reported urgency, social sourcing, loss recovery, screenshot anchoring, essential capital, size drift, exit uncertainty and peer pressure. Feedback is educational. It is not a clinical instrument.

Twenty-one questions are sampled in seven groups of three. Each session draws two distinct items from each group, assigns one to pre and one to post, then shuffles both forms. Scores are percentages correct. Independent practice and intervention participants receive the same short lessons. Controls move directly to post. The database guards stage transitions in transactions and a participant cannot enrol the same session twice.

For a completed participant i, gainᵢ = postᵢ − preᵢ in percentage points. Estimated effect = average gain in Intervention − average gain in Control. Participants are assigned independently with equal probability. The manager displays completed counts, pending rows and null ATE when either arm lacks observations. The manager exports anonymous IDs without names or email addresses. Synthetic seed records, practice runs and enrolled participants are kept distinct. No power calculation, statistical significance or externally validated outcome is implied. Unbalanced allocation, missing follow-up, alternate-form difficulty and self-selection can affect this complete-case estimate. Participants in a supervised study need separate informed consent and an appropriate study protocol.

The observatory cites the SEBI three-year equity F&O study for FY22–FY24. Its population covers individual equity derivatives traders across ages. It cannot isolate a causal mechanism, the 18–29 subgroup, or the probability of loss for a particular index option. [SEBI release, 23 September 2024](https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-crores-over-three-years_86906.html)

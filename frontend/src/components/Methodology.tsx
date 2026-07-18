import "./Methodology.css";

export default function Methodology() {
  return (
    <div className="mt-root">
      <section className="mt-section">
        <h2>About this project</h2>
        <p>
          This tool is built on 2,789 historical paddy (rice) field records from the Cuddalore and
          Kallakurichi districts of Tamil Nadu, India — 45 raw columns covering location, variety,
          soil type, sowing method, farm size, a fixed fertilizer/pesticide input schedule, weather
          across four growth-stage windows, and final yield. Every feature on this site is derived
          from that dataset using an explicit, checkable statistical method — nothing is a black box,
          and every result below states what it can and can't actually tell you.
        </p>
      </section>

      <section className="mt-section">
        <h2>Compare to similar farms</h2>
        <p>
          Farms are grouped into 72 cohorts by (Agriblock × Variety × Soil Type × Nursery method) —
          every combination present in the data, each with at least 20 farms. Your yield is placed
          on that group's empirical percentile curve (10th/25th/50th/75th/90th, computed directly
          from the historical data with no model fitting) via piecewise-linear interpolation. This is
          descriptive statistics: it tells you where you rank among historical peers, not why.
        </p>
      </section>

      <section className="mt-section">
        <h2>Predict my yield</h2>
        <p>
          A gradient-boosted quantile regression model (5 independent models, one per quantile:
          p10/p25/p50/p75/p90) predicts yield-per-hectare from the five features known before
          planting: Hectares, Variety, Agriblock, Soil Type, Nursery method.
        </p>
        <p>
          Those five features weren't guessed — they came from replicating a five-method wrapper
          feature-selection ensemble (Backward Elimination, RF-based stepwise selection, RF
          SelectFromModel, Recursive Feature Elimination, Gradient Boosting importance) from a
          published paper on paddy yield prediction, adapted to this dataset's actual yield target
          and restricted to attributes a farmer can supply before the season starts — weather and
          post-harvest measurements were excluded even though some tested as "selected," because
          they aren't known yet at decision time.
        </p>
        <p>
          The model is validated with 5-fold cross-validation, reporting both R² (currently ~0.47,
          meaning roughly half of yield variation is explained by these five factors) and — more
          importantly — <em>interval coverage</em>: whether the predicted 80% interval actually
          contains the true yield about 80% of the time on data the model never saw. A model can
          have a mediocre R² and still be honest, if its uncertainty intervals are well-calibrated;
          that's the property actually checked here, not just point accuracy.
        </p>
      </section>

      <section className="mt-section">
        <h2>Ask for tips</h2>
        <p>
          This calls an LLM (Gemini), but not as a general-purpose chatbot: every request is
          grounded with the farmer's actual peer-group percentile data, the fixed input recipe, and
          the predictor's own cross-validated metrics, injected as context before the question is
          answered. The model is instructed to cite those numbers and to say plainly when a factor
          (like soil type or sowing method) has been shown to barely matter, rather than manufacture
          advice. The chart shown alongside each answer is the same real percentile data described
          above, not something the LLM generated.
        </p>
      </section>

      <section className="mt-section">
        <h2>Growing season tracker</h2>
        <p>
          The input schedule (what to apply and when) comes directly from the dataset's fixed
          recipe — every historical farm used the identical per-hectare rate for seed, fertilizer,
          and pesticide, confirmed by checking that each recipe column divided by farm size has
          exactly one unique value across all 2,789 rows.
        </p>
        <p>
          The weather check-in is a separate OLS regression: yield-per-hectare on farm factors plus
          every weather variable, fit on the full historical dataset (past weather is known, unlike
          a farmer's future weather). Only variables that come back statistically significant
          (p&lt;0.05) are used to estimate a yield impact — insignificant ones are shown but
          explicitly labeled as having no proven effect, so the app never invents advice from noise.
        </p>
        <p>
          Each significant estimate carries a 95% confidence interval propagated from the
          regression coefficient's own standard error — displayed as a range, not a single
          misleadingly-precise number. Two caveats are surfaced directly in the app rather than
          hidden: the CI doesn't additionally account for the peer group's historical average being
          estimated from a small sample (~20–80 farms), and when multiple variables are checked in
          together, summing their individual intervals assumes independence that isn't strictly
          true, since they come from the same regression.
        </p>
        <p>
          Only rainfall gets an actionable recommendation (irrigate/drain), because it's the one
          variable a farmer can actually substitute for (a standard 1mm-rain ≈ 1mm-irrigation
          water-balance rule of thumb — explicitly labeled as a convention, not a fitted estimate,
          since irrigation amount isn't a column in this dataset at all). Temperature, humidity, and
          wind speed can be statistically significant but are still not farmer-controllable in an
          open field, so they're reported for expectation-setting only, never as an action item.
        </p>
        <p>
          One collinearity issue was caught and fixed during development: each window's rainfall
          and "accumulated intensity" columns summed to an exact constant (zero variance) across
          every row — meaning AI carried no independent information at all. It was dropped entirely
          from the regression rather than left in to silently produce arbitrary, unstable
          coefficients — the same class of problem as the fixed recipe columns being collinear with
          farm size, caught earlier in this project.
        </p>
      </section>

      <section className="mt-section">
        <h2>What didn't work (reported, not hidden)</h2>
        <p>
          Three separate analyses came back as honest null results, and are documented rather than
          discarded:
        </p>
        <ul>
          <li>
            A classifier predicting <strong>soil type</strong> from every other available feature
            (variety, weather, yield, farm size) never beat the majority-class baseline — soil type
            is a geological property, not caused by farming choices or outcomes, so this is the
            expected result, not a bug.
          </li>
          <li>
            A classifier predicting <strong>which variety a farmer historically chose</strong> from
            their location/soil/nursery/farm size also never beat baseline — variety choice isn't
            correlated with those factors in this data.
          </li>
          <li>
            An outcome-based variety <em>recommender</em> (simulate predicted yield under each of
            the 3 varieties, holding a farmer's profile fixed) produced "no meaningful difference"
            for all 72 tested profiles — variety matters in aggregate, but not enough, holding
            location/soil/nursery/size constant, to pick a confident winner for any specific farmer.
          </li>
        </ul>
      </section>

      <section className="mt-section">
        <h2>Principles applied throughout</h2>
        <ul>
          <li>Every "significant" claim is checked against a p-value or a majority-class baseline, not asserted from a raw score.</li>
          <li>Point estimates are paired with an honest uncertainty range wherever one can be computed, and the range's own limitations are stated.</li>
          <li>Collinear or redundant features are identified and excluded rather than left to produce unstable, misleading coefficients.</li>
          <li>Statistical association is never described as causation, and correlational advice is separated from things a farmer can't actually control.</li>
          <li>Null results are reported as findings, not buried as failed experiments.</li>
        </ul>
      </section>
    </div>
  );
}

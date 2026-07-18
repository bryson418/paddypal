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
          The model is validated with 5-fold <strong>group</strong> cross-validation: folds are
          split by (Agriblock × Variety × Soil Type × Nursery) combination, not by row, so no farm
          in a test fold shares its full profile with any farm the model trained on. A plain
          row-based split let the model partly memorize a combo's typical yield instead of
          generalizing to unseen ones — group-based CV is the honest number. It reports both R²
          (currently ~0.46, meaning roughly half of yield variation is explained by these five
          factors) and — more importantly — <em>interval coverage</em>: whether the predicted 80%
          interval actually contains the true yield about 80% of the time on data the model never
          saw. A model can have a mediocre R² and still be honest, if its uncertainty intervals are
          well-calibrated; that's the property actually checked here, not just point accuracy.
        </p>
        <p>
          The feature-selection result is independently cross-checked by a completely different
          method: a classical ANCOVA (OLS with Hectares as a continuous covariate and the four
          categorical factors) tests each factor's significance directly. It agrees with the
          feature-selection ensemble's backward elimination: only <strong>Hectares</strong> and{" "}
          <strong>Variety</strong> come back statistically significant (p≈2×10⁻²⁸⁴ and p≈1×10⁻⁵);
          Agriblock, Soil Type, and Nursery don't. Two unrelated methods landing on the same answer
          is stronger evidence than either alone.
        </p>
      </section>

      <section className="mt-section">
        <h2>Ask for tips</h2>
        <p>
          This calls an LLM (Gemini), but not as a general-purpose chatbot: every request is
          grounded with the farmer's actual peer-group percentile data, the fixed input recipe, the
          predictor's cross-validated metrics, and the ANCOVA p-values above, injected as context
          before the question is answered. The model is instructed to use those numbers rather than
          its own general knowledge to judge which factors matter, to never state a specific number
          it wasn't actually given, and to lead with the answer instead of a "based on historical
          data" preamble.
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
          The weather check-in deliberately does <em>not</em> fit a regression to estimate each
          weather variable's yield impact. Weather in this dataset takes only 6 distinct values in
          the entire 2,789-row dataset — one fixed reading per Agriblock, with no per-farm or
          per-season variation. That's nowhere near enough data to support a statistically
          defensible causal estimate for 20 separate weather variables (an earlier version tried
          exactly this fit; its design matrix had a condition number of ~4×10¹⁸, effectively
          singular). Instead, the check-in compares what a farmer observed to their peer group's
          historical average and reports the gap descriptively — above/below typical — with no
          invented yield-impact number attached.
        </p>
        <p>
          Only rainfall gets an actionable suggestion (irrigate/drain), and it's a plain water-
          balance rule of thumb (1mm rain ≈ 1mm irrigation), explicitly labeled as a convention, not
          a fitted estimate — irrigation amount isn't even a column in this dataset. Temperature,
          humidity, and wind speed are shown for expectation-setting only, since they aren't
          farmer-controllable in an open field regardless of what the data says about them.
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
            (variety, weather, yield, farm size), evaluated with 5-fold cross-validation, never
            beat the majority-class baseline (54.5% accuracy) — every classifier landed within
            about 1-4 points below it. Soil type is a geological property, not caused by farming
            choices or outcomes, so this is the expected result, not a bug.
          </li>
          <li>
            A classifier predicting <strong>which variety a farmer historically chose</strong> from
            their location/soil/nursery/farm size, also cross-validated, landed within about 2
            points either side of the 38% majority-class baseline — variety choice isn't
            meaningfully correlated with those factors in this data.
          </li>
          <li>
            An outcome-based variety <em>recommender</em> (simulate predicted yield under each of
            the 3 varieties, holding a farmer's profile fixed) produced "no meaningful difference"
            for all 24 distinct (Agriblock × Soil Type × Nursery) profiles in the data — variety
            matters in aggregate (it's one of the two ANCOVA-significant factors above), but not
            enough, holding location/soil/nursery/size constant, to pick a confident winner for any
            specific farmer.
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

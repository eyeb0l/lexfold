# Can coinciding dates conceal a different rule?

Local design note, 13 December 2026. We know the old and new texts of section 261, the saving and the example of a night outside prison before departure. We have read the projected guidance, including the four earlier return examples, the 467-day illustration and the three 2026 examples. We know that the calculation to the first scheduled release day can coincide across the change. This is an explanatory exercise following a discovery.

## Cut-off

Record separately the day of removal from prison under section 260, the subsequent removal from the UK and the appointed day. Assume both events happened, in that order. Several events can happen on one day. Stipulate a later UK return, without deciding whether it gives rise to detention. Apply only the express date comparisons, leaving open the reference of “removal” in the saving.

* Which pairs satisfy neither date condition if the saving looks at UK removal and section 261(a) looks at prison departure? Could both be satisfied?
* Compare all four choices of field for the two date tests. Which observations distinguish any two choices? How many cases would it take to tell all four apart using both results, or just the later rule?
* When one event alone is observed, bound the other by a non-negative interval. Find the exact regions where two completions with different results remain possible. No universal time limit is assumed.

## Arithmetic

Test a second problem separately. Compare two calendars suggested by the worked examples in Prison Service Instruction 04/2013. Use a single fixed term. Supply the dates as data. Leave the original sentence calculation, remand credit, rounding, sentence type, detention authority, exceptions and operational release arrangements outside the model.

* In the first calendar, start from the balance of the days following removal from prison through the original conditional release date inclusive, counted from the first day back in custody inclusive. Cap the result at original expiry. Keep expiry unchanged.
* In the second, postpone both dates by each whole day strictly between departure from prison and return to custody. Assume the intervening days all qualify. Do not include either endpoint.
* Hold the four inputs constant and apply both formulas even though only one could govern. Characterise exactly when their release dates coincide and when both endpoints coincide. Show the size of any discrepancy. Give a case that distinguishes them by the expiry date alone and a case that distinguishes them on release too.
* Check the day arithmetic in the published return examples, accounting separately for any further interval out of custody. Do not manufacture dates that the examples omit. Distinguish an application of an inclusive balance from the addition of a delay.

The first calendar follows the administrative examples. The old section 261(6) refers to UK removal. Its relationship to the guidance, the legally relevant basis of detention on intervening days, any directions and the effect of transitional rules are legal questions. No model output decides these. An example fixing only one removal date cannot establish that both dates coincided in fact.

Use the same inputs for a separate calendar computation and Lean. Export the proofs, hold their types fixed and challenge the checker with changes that preserve ordinary examples but alter a boundary. Record the selected grid, held-out information, disconfirming results and omissions. A locally recorded design and a second implementation do not establish independent legal review.

import Language

namespace Lexfold.Language

variable {R K L : Type} [DecidableEq K] [DecidableEq L]

example : ∀ (rs : List R) (f : R → K) vote rule,
    errors rs f vote rule = ((values rs f).map fun k =>
      if rule k then no rs f vote k else yes rs f vote k).sum := by_value
example : ∀ (rs : List R) (f : R → K) vote rule,
    bound rs f vote ≤ errors rs f vote rule := lower_bound
example : ∀ (rs : List R) (f : R → K) vote,
    errors rs f vote (majority rs f vote) = bound rs f vote := attained
example : ∀ (rs : List R) (f : R → K) (reduce : K → L) vote,
    bound rs f vote ≤ bound rs (reduce ∘ f) vote := refinement
example : ∀ (rs : List R) (f : R → K) vote,
    Covers rs f vote (review rs f vote) := covers_all
example : ∀ (rs : List R) (f : R → K) vote rule, Covers rs f vote rule →
    opened rs f (review rs f vote) ≤ opened rs f rule := least_reading
example : ∀ a b, scores a b =
    [(11+a.toNat+b.toNat, 67), (11+a.toNat+b.toNat, 67), (9+a.toNat+b.toNat, 56),
     (7+a.toNat, 49+b.toNat), (2+a.toNat, 14+4*a.toNat+b.toNat),
     (1+a.toNat, 13+2*a.toNat+b.toNat), (0, 11+a.toNat+b.toNat)] := sharp_scores
example : ∀ c d r, r ∈ sample → resolve c d r = true →
    yearOfTotal r.hits.length = r.year := positive_year
example : ∀ c d (f : Reading → K),
    (∀ x ∈ sample, ∀ y ∈ sample, f x = f y → x.hits.length = y.hits.length) →
    sample.countP (fun x =>
      resolve c d x && transfer sample f (resolve c d) x) = 0 := no_reuse
example : ∀ c d v, v ≠ .anyHit → v ≠ .overrule →
    sample.countP (fun x =>
      resolve c d x && transfer sample (project v) (resolve c d) x) = 0 := detailed_views

end Lexfold.Language

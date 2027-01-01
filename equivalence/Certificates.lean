import Std

/- Finite disjoint atoms. Integer weights have a single common denominator.
   The list is an accounting ledger. Its physical interpretation as unique
   program cylinders, and the truth of the implication rules, are external. -/
namespace NLUS
open Classical
variable {α : Type}

noncomputable def charge (w : α → Nat) (P : α → Prop) : List α → Nat
  | [] => 0
  | a :: xs => (if P a then w a else 0) + charge w P xs

theorem mono (w : α → Nat) (xs : List α) {P Q : α → Prop}
    (h : ∀ a, P a → Q a) : charge w P xs ≤ charge w Q xs := by
  induction xs with
  | nil => simp [charge]
  | cons a xs ih =>
    simp only [charge]
    apply Nat.add_le_add _ ih
    by_cases hp : P a
    · simp [hp, h a hp]
    · simp [hp]

theorem union_charge (w : α → Nat) (xs : List α) (H P : α → Prop) :
    charge w (fun a => H a ∨ P a) xs =
      charge w H xs + charge w (fun a => P a ∧ ¬ H a) xs := by
  induction xs with
  | nil => simp [charge]
  | cons a xs ih =>
    by_cases h : H a <;> by_cases p : P a <;> simp [charge, h, p, ih] <;> omega

theorem residual (w : α → Nat) (xs : List α) (H P stops : α → Prop)
    (target : Prop) (b : Nat) (upper : charge w stops xs ≤ b)
    (known : ∀ a, H a → stops a) (imp : target → ∀ a, P a → stops a)
    (small : b - charge w H xs < charge w (fun a => P a ∧ ¬ H a) xs) : ¬ target := by
  intro ht
  have h := mono w xs (P := fun a => H a ∨ P a) (Q := stops)
    (fun a ha => ha.elim (known a) (imp ht a))
  rw [union_charge] at h
  omega

-- A rule is allowed to have a conjunction of arbitrary antecedents.
structure Rule (α : Type) where
  premise : α → Prop
  conclusion : α

def Closed (rules : List (Rule α)) (X : α → Prop) : Prop :=
  ∀ r ∈ rules, (∀ a, r.premise a → X a) → X r.conclusion

def Extends (A B : α → Prop) : Prop := ∀ a, A a → B a

def forced (rules : List (Rule α)) (seed : α → Prop) (a : α) : Prop :=
  ∀ X, Closed rules X → Extends seed X → X a

theorem least_closed (rules : List (Rule α)) (seed : α → Prop) :
    Closed rules (forced rules seed) := by
  intro r hr hs X hx hseed
  exact hx r hr fun a ha => hs a ha X hx hseed

theorem exact_budget (rules : List (Rule α)) (seed banned : α → Prop)
    (w : α → Nat) (xs : List α) (b : Nat) :
    (∃ X, Closed rules X ∧ Extends seed X ∧ (∀ a, X a → ¬ banned a) ∧ charge w X xs ≤ b)
    ↔ (∀ a, forced rules seed a → ¬ banned a) ∧ charge w (forced rules seed) xs ≤ b := by
  constructor
  · rintro ⟨X,hx,hs,hb,hw⟩
    have sub : ∀ a, forced rules seed a → X a := fun _ ha => ha X hx hs
    exact ⟨fun a ha => hb a (sub a ha), Nat.le_trans (mono w xs sub) hw⟩
  · rintro ⟨hb,hw⟩
    exact ⟨forced rules seed, least_closed rules seed,
           fun a ha _ _ hs => hs a ha, hb, hw⟩

#print axioms residual
#print axioms exact_budget
end NLUS

namespace NLUS
-- For any class, preserving the quota of each source means covering
-- their largest certified transfer requirement. Sum the code weights
-- only once, over the disjoint original source ledger.
def need (f : α → Nat) : List α → Nat
  | [] => 0
  | x :: xs => max (f x) (need f xs)

theorem need_iff (f : α → Nat) (xs : List α) (q : Nat) :
    need f xs ≤ q ↔ ∀ a ∈ xs, f a ≤ q := by
  induction xs with
  | nil => simp [need]
  | cons x xs ih => simp only [need, List.forall_mem_cons, ← ih]
                    omega

-- The numeric part of the two-error packing bound. The tree-to-integer
-- hypotheses are separately proved in the research note.
theorem transported (B delta root old added price newPrice : Nat)
    (rank : old * price ≤ B) (one : 1 ≤ price)
    (original : newPrice ≤ 2 * price + delta)
    (absolute : newPrice ≤ 6 * B)
    (extra : added ≤ min B (delta * root)) :
    (old + added) * newPrice ≤ 2 * B + B * delta + 6 * B * min B (delta * root) := by
  have ho : old ≤ B := by
    have := Nat.mul_le_mul_left old one
    omega
  rw [Nat.add_mul]
  apply Nat.add_le_add
  · apply Nat.le_trans (Nat.mul_le_mul_left old original)
    rw [Nat.mul_add, ← Nat.mul_assoc, Nat.mul_comm old 2, Nat.mul_assoc]
    exact Nat.add_le_add (Nat.mul_le_mul_left 2 rank) (Nat.mul_le_mul_right delta ho)
  · rw [Nat.mul_comm]
    exact Nat.mul_le_mul absolute extra

#print axioms need_iff
#print axioms transported
end NLUS

namespace NLUS
-- n i counts the distinct i-th ancestors of runs active at the old cutoff.
-- Each of n i parents supplies at most width i children. The tree argument
-- gives (width i) * n(i+1) <= C, with C = j * B for a j-level frontier.
theorem frontier_power (n width : Nat → Nat) (C j : Nat)
    (root : n 0 = 1)
    (branching : ∀ i, i < j → n (i+1) ≤ n i * width i)
    (window : ∀ i, i < j → width i * n (i+1) ≤ C) :
    n j ^ (2^j) ≤ C ^ (2^j - 1) := by
  induction j with
  | zero => simp [root]
  | succ k ih =>
    have prev := ih (fun i hi => branching i (by omega)) (fun i hi => window i (by omega))
    have square : n (k+1) ^ 2 ≤ n k * C := by
      rw [Nat.pow_two]
      apply Nat.le_trans (Nat.mul_le_mul_right _ (branching k (by omega)))
      rw [Nat.mul_assoc]
      exact Nat.mul_le_mul_left _ (window k (by omega))
    have pos : 0 < 2^k := Nat.pow_pos (by decide)
    have ex : 2^(k+1) - 1 = (2^k - 1) + 2^k := by
      rw [Nat.pow_succ]
      omega
    rw [ex, Nat.pow_succ 2 k, Nat.mul_comm (2^k) 2, Nat.pow_mul, Nat.pow_add]
    apply Nat.le_trans (Nat.pow_le_pow_left square (2^k))
    rw [Nat.mul_pow]
    exact Nat.mul_le_mul_right _ prev

#print axioms frontier_power
end NLUS

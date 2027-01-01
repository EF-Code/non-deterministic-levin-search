import Std

namespace Hidden

/- One physical fork (step k) starts an earlier parent. The common
   prefix ends just before k. Its child starts on step s. The contender
   reaches physical depth u by the end of its source suffix of length x.
   The earlier child's source start is at suffix position y. -/
def key (k s δ : Nat) := s + min δ (s-k)

theorem visible {k s δ u x y : Nat} (ordered : k ≤ s)
    (early : y ≤ s-k+1) (stretch : u+1 ≤ k+2*x)
    (pad : u+1 ≤ k+x+δ) (seen : key k s δ ≤ u) : y ≤ x := by
  unfold key at seen
  omega

-- Each earlier entry may have a different common prefix.
structure Entry where
  k : Nat
  s : Nat
  x : Nat
  y : Nat

def Compatible (δ u : Nat) (p : Entry) : Prop :=
  p.k ≤ p.s ∧ p.y ≤ p.s-p.k+1 ∧ u+1 ≤ p.k+2*p.x ∧ u+1 ≤ p.k+p.x+δ

def physical (δ u : Nat) (xs : List Entry) :=
  xs.countP (fun p => decide (key p.k p.s δ ≤ u))

def logical (xs : List Entry) := xs.countP (fun p => decide (p.y ≤ p.x))

theorem rank_lower (δ u : Nat) (xs : List Entry)
    (valid : ∀ p ∈ xs, Compatible δ u p) : physical δ u xs ≤ logical xs := by
  induction xs with
  | nil => simp [physical, logical]
  | cons p ps ih =>
    have tail := ih (fun p hp => valid p (List.mem_cons_of_mem _ hp))
    obtain ⟨hk,hy,hx,hd⟩ := valid p (by simp)
    unfold physical logical at *
    by_cases h : key p.k p.s δ ≤ u
    · have h' := visible hk hy hx hd h
      simpa [List.countP_cons, h, h']
    · simp [List.countP_cons, h]
      omega

-- Number of admitted children plus current, multiplied by source need.
theorem admission (r R B t z δ : Nat) (hr : 0 < r) (rank : r ≤ R)
    (promise : R*t ≤ B) (stretch : z ≤ 2*t) (pad : z ≤ t+δ) :
    z ≤ (B/r) + min (B/r) δ := by
  have ht : t ≤ B/r := by
    apply (Nat.le_div_iff_mul_le hr).mpr
    rw [Nat.mul_comm]
    exact Nat.le_trans (Nat.mul_le_mul_right _ rank) promise
  omega

/- The packing argument. F counts earlier-parent starts up to the
   specified position. A row is sorted by physical start, with no ties.
   A child at a passes the delayed cutoff a+L-1-D. Remove it if the
   same count fails at the ordinary cutoff a+L-1. -/
def bad (F : Nat → Nat) (N L a : Nat) := decide (N ≤ F (a+L-1))

theorem span (xs : List Nat) (lo hi : Nat)
    (ord : xs.Pairwise (· < ·)) (box : ∀ x ∈ xs, lo ≤ x ∧ x < hi) :
    xs.length + lo ≤ max lo hi := by
  induction xs generalizing lo with
  | nil => simp; omega
  | cons x xs ih =>
    obtain ⟨h,ht⟩ := List.pairwise_cons.mp ord
    have hx := box x (by simp)
    have next := ih (x+1) ht (fun y hy =>
      ⟨h y hy, (box y (List.mem_cons_of_mem _ hy)).2⟩)
    rw [List.length_cons]
    omega

theorem trim (F : Nat → Nat) (N L D : Nat) (xs : List Nat)
    (mono : ∀ x y, x ≤ y → F x ≤ F y)
    (ord : xs.Pairwise (· < ·))
    (admit : ∀ x ∈ xs, F (x+L-1-D) < N) :
    (xs.filter (bad F N L)).length ≤ D ∧
    ∀ x ∈ xs.filter (fun a => !(bad F N L a)), F (x+L-1) < N := by
  constructor
  · have sorted := ord.sublist (List.filter_sublist (p := bad F N L))
    have info : ∀ x ∈ xs.filter (bad F N L), N ≤ F (x+L-1) ∧ F (x+L-1-D) < N := by
      intro x hx
      simp [bad] at hx
      exact ⟨hx.2, admit x hx.1⟩
    generalize xs.filter (bad F N L) = ys at *
    cases ys with
    | nil => simp
    | cons a ys =>
      have ha := (info a (by simp)).1
      have range : ∀ x ∈ a::ys, a ≤ x ∧ x < a+D := by
        intro x hx
        have hx' := (info x hx).2
        constructor
        · rcases List.mem_cons.mp hx with rfl | hy
          · omega
          · exact Nat.le_of_lt ((List.pairwise_cons.mp sorted).1 x hy)
        · apply Classical.byContradiction
          intro h
          have := mono (a+L-1) (x+L-1-D) (by omega)
          omega
      have := span (a::ys) a (a+D) sorted range
      omega
  · intro x hx
    simp [bad] at hx
    exact hx.2

#print axioms rank_lower
#print axioms admission
#print axioms trim
end Hidden

namespace Hidden

-- After removing obligations shared by every origin in the aligned family,
-- each residual origin has one disjoint block. Messages are bins, empty
-- bins allowed. A partition is feasible exactly when its total capacity
-- covers the residual count.
theorem capacity (q K z : Nat) :
    (∃ sizes : List Nat, sizes.length = q ∧ sizes.sum = z ∧
      ∀ n ∈ sizes, n ≤ K) ↔ z ≤ q*K := by
  induction q generalizing z with
  | zero =>
    simp [eq_comm]
  | succ q ih =>
    rw [Nat.succ_mul]
    constructor
    · rintro ⟨sizes,hq,hz,hK⟩
      cases sizes with
      | nil => simp at hq
      | cons n ns =>
        have bound := (ih ns.sum).mp
          ⟨ns, by simpa using hq, rfl, fun a ha => hK a (List.mem_cons_of_mem n ha)⟩
        have first := hK n (by simp)
        rw [List.sum_cons] at hz
        omega
    · intro hz
      obtain ⟨ns,hl,hs,hK⟩ := (ih (z-K)).mpr (by omega)
      refine ⟨min z K :: ns, by simp [hl], ?_, ?_⟩
      · rw [List.sum_cons, hs]
        omega
      · intro n hn
        rcases List.mem_cons.mp hn with rfl | h
        · omega
        · exact hK n h

theorem block_minimum (q z k : Nat) (positive : 0 < q) :
    (∃ sizes : List Nat, sizes.length = q ∧ sizes.sum = z ∧
      ∀ n ∈ sizes, n ≤ k) ↔ (z+q-1)/q ≤ k := by
  rw [capacity, Nat.mul_comm q k]
  have div := Nat.div_lt_iff_lt_mul positive (x := z+q-1) (y := k+1)
  rw [Nat.succ_mul] at div
  omega

#print axioms block_minimum
end Hidden

namespace Hidden
-- The counts are numbers of tuples assigned to each possible message.
-- Every assigned p-tuple uses only the K or fewer names in that message.
theorem half_covered (m b K : Nat) (counts : List Nat)
    (messages : counts.length ≤ 2^b)
    (tuples : counts.sum = m^(b+1))
    (perMessage : ∀ n ∈ counts, n ≤ K^(b+1)) :
    m ≤ 2*K := by
  have bound : ∀ xs : List Nat, (∀ n ∈ xs, n ≤ K^(b+1)) →
      xs.sum ≤ xs.length * K^(b+1) := by
    intro xs
    induction xs with
    | nil => simp
    | cons n ns ih =>
      intro H
      have small := H n (by simp)
      have tail := ih (fun v hv => H v (List.mem_cons_of_mem _ hv))
      rw [List.sum_cons, List.length_cons, Nat.succ_mul]
      omega
  have pow : m^(b+1) ≤ (2*K)^(b+1) := by
    rw [← tuples, Nat.mul_pow]
    apply Nat.le_trans (bound counts perMessage)
    apply Nat.mul_le_mul_right
    exact Nat.le_trans messages (Nat.pow_le_pow_right (by decide) (by omega))
  apply Classical.byContradiction
  intro h
  exact Nat.not_lt_of_le pow (Nat.pow_lt_pow_left (by omega) (by omega))

#print axioms half_covered
end Hidden

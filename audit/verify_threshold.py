"""Rational checks for the finite advantage and the shared-bit construction."""
from fractions import Fraction as F

PLUS = F(33, 64)


def initial(size, count):
    """Scaled success bound after the local seven and a uniform continuation."""
    return size - F((size-13)*(size-count)*(size-count-1), (size-7)*(size-8))


def ordinary(size, count):
    return 2*count - F(count**2, size)


def advantage(size, n):
    """Expected score minus 3n/2 for n probes, including any partial group."""
    half, shift = size//2, 3*size//256
    value = 0
    for first, weight in [(half+shift, PLUS), (half-shift, 1-PLUS)]:
        done = min(n, first)
        whole, partial = divmod(n-done, half)
        value += weight*(min(initial(size, done), ordinary(size, done))
                         + whole*ordinary(size, half) + ordinary(size, partial))
    return value - F(3*n, 2)


def verify_shift():
    size = 512
    # For larger permitted sizes the generic error of one is sufficient.
    for q in (250, 262):
        assert initial(size, q) >= ordinary(size, q)
    for n in range(7, size//4):
        assert min(initial(size, n), ordinary(size, n)) >= F(8, 5)*(n+1)
    # Up to the first larger quota, then one full period.
    minimum = min(advantage(size, n) for n in range(128, 262+256))
    assert minimum >= F(3, 2)+F(size, 2048)
    a = F(3, 256)
    gain = a/32-a*a
    loss = a/64+a*a
    periodic = (1-PLUS)*2*a*(F(1, 2)-2*a)-loss
    assert gain*32768 > 1
    assert min(F(1, 16)-F(1, 512), a/2-a*a-F(1, 512), periodic) > F(3, 1024)+F(1, 2048)
    # Cap window and full enumeration comparison.
    assert F(3, 2)*(F(1, 2)-a) > F(751, 1000)*(F(24, 25)+F(1, 4*511))
    assert F(4, 5)-F(1, 512) > F(79, 100)
    assert F(4, 65536)*F(101, 100) < F(1, 2048)
    return minimum, gain, periodic


def verify_power():
    # Candidate maxima at z=3/2 and z=2, p=4/3. Cube to clear radicals.
    assert 2**3*2**4 < 3**3*F(3, 2)**4
    # The log derivative test changes direction at 7/4.
    assert 2*(F(3, 2)-1) == 2*(2-F(3, 2)) == 1
    assert 3*(2-F(7, 4)) == F(7, 4)-1


def verify_comparison():
    # Worst permitted eta and lambda. The proof also uses lambda*s >= 8192.
    eta = F(1, 256)
    ratio = F(3, 4)+eta/16
    assert F(3, 4)*128-1-1 > 128/8
    assert 128-8 > 128/2
    # Intermediate n has n >= s/32; allow the loss of one probe and one score unit.
    assert F(3, 2)-eta-F(3*32, 2**20) > ratio*(2-F(1, 32)+F(1, 512))
    assert (F(3, 2)-eta)*F(45, 100)-F(3, 2**20) > ratio*F(77, 100)
    assert 1-(1-F(51, 100))**2+F(1, 4*511) < F(77, 100)
    assert F(1, 2)+eta+F(1, 512) < F(51, 100)


if __name__ == '__main__':
    print('Minimum excess at 512, completion and periodic coefficients:', *verify_shift())
    verify_power()
    verify_comparison()
    print('Power inequality endpoints and comparison constants verified')

import math
from scipy.stats import norm

class BlackScholesModel:
    def __init__(self, S, K, T, r, sigma, q=0.0):
        """
        Initialize the Black-Scholes Model parameters.
        :param S: Current stock price
        :param K: Strike price
        :param T: Time to maturity (in years)
        :param r: Risk-free interest rate (annualized)
        :param sigma: Volatility of the underlying stock (annualized)
        :param q: Dividend yield (annualized)
        """
        self.S = float(S)
        self.K = float(K)
        self.T = float(T)
        self.r = float(r)
        self.sigma = float(sigma)
        self.q = float(q)

        # Avoid division by zero issues for expired options
        if self.T <= 0:
            self.T = 1e-5

        self.d1 = (math.log(self.S / self.K) + (self.r - self.q + 0.5 * self.sigma ** 2) * self.T) / (self.sigma * math.sqrt(self.T))
        self.d2 = self.d1 - self.sigma * math.sqrt(self.T)

    def call_price(self):
        """Calculate theoretical Call Option Price"""
        if self.T <= 1e-5:
            return max(0.0, self.S - self.K)
        
        return (self.S * math.exp(-self.q * self.T) * norm.cdf(self.d1) - 
                self.K * math.exp(-self.r * self.T) * norm.cdf(self.d2))

    def put_price(self):
        """Calculate theoretical Put Option Price"""
        if self.T <= 1e-5:
            return max(0.0, self.K - self.S)
            
        return (self.K * math.exp(-self.r * self.T) * norm.cdf(-self.d2) - 
                self.S * math.exp(-self.q * self.T) * norm.cdf(-self.d1))

    def call_delta(self):
        return math.exp(-self.q * self.T) * norm.cdf(self.d1)

    def put_delta(self):
        return math.exp(-self.q * self.T) * (norm.cdf(self.d1) - 1)

    def gamma(self):
        return (math.exp(-self.q * self.T) * norm.pdf(self.d1)) / (self.S * self.sigma * math.sqrt(self.T))

    def vega(self):
        # Vega is typically reported as value change per 1% change in volatility
        return (self.S * math.exp(-self.q * self.T) * norm.pdf(self.d1) * math.sqrt(self.T)) / 100

    def call_theta(self):
        # Theta is typically reported as value change per 1 day change in time
        term1 = -(self.S * self.sigma * math.exp(-self.q * self.T) * norm.pdf(self.d1)) / (2 * math.sqrt(self.T))
        term2 = self.r * self.K * math.exp(-self.r * self.T) * norm.cdf(self.d2)
        term3 = self.q * self.S * math.exp(-self.q * self.T) * norm.cdf(self.d1)
        return (term1 - term2 + term3) / 365

    def put_theta(self):
        term1 = -(self.S * self.sigma * math.exp(-self.q * self.T) * norm.pdf(self.d1)) / (2 * math.sqrt(self.T))
        term2 = self.r * self.K * math.exp(-self.r * self.T) * norm.cdf(-self.d2)
        term3 = self.q * self.S * math.exp(-self.q * self.T) * norm.cdf(-self.d1)
        return (term1 + term2 - term3) / 365

    def call_rho(self):
        return (self.K * self.T * math.exp(-self.r * self.T) * norm.cdf(self.d2)) / 100

    def put_rho(self):
        return (-self.K * self.T * math.exp(-self.r * self.T) * norm.cdf(-self.d2)) / 100

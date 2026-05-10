export default function Footer() {
  return (
    <footer
      className="py-10 border-t"
      style={{ borderColor: 'var(--color-border)' }}
    >
      <div className="max-w-6xl mx-auto px-6">
        <div className="grid md:grid-cols-4 gap-8 mb-8">
          {/* Brand */}
          <div className="md:col-span-2">
            <div className="flex items-center gap-3 mb-3">
              <div
                className="w-9 h-9 rounded-md flex items-center justify-center"
                style={{ backgroundColor: 'var(--color-brand-primary)' }}
              >
                <span className="material-symbols-outlined text-white text-[20px]">agriculture</span>
              </div>
              <div>
                <div
                  className="font-semibold tracking-tight"
                  style={{ fontFamily: 'var(--font-display)', color: 'var(--color-ink-primary)' }}
                >
                  Lactara
                </div>
                <div
                  className="text-[10px] uppercase tracking-[0.18em]"
                  style={{ color: 'var(--color-ink-muted)' }}
                >
                  Nine specialists, one assistant
                </div>
              </div>
            </div>
            <p
              className="text-xs max-w-md"
              style={{ color: 'var(--color-ink-muted)', lineHeight: 1.6 }}
            >
              Built at IIT Kharagpur, Department of Agricultural &amp; Food
              Engineering. Educational research project — not a substitute
              for veterinary or food-safety professionals.
            </p>
          </div>

          {/* Product links */}
          <div>
            <div
              className="text-[10px] font-bold uppercase tracking-wider mb-3"
              style={{ color: 'var(--color-ink-muted)' }}
            >
              Product
            </div>
            <ul className="space-y-2 text-xs" style={{ color: 'var(--color-ink-secondary)' }}>
              <li><a href="#about-highlights" className="hover:underline">About</a></li>
              <li><a href="#features" className="hover:underline">Specialists</a></li>
              <li><a href="#how-it-works" className="hover:underline">How it works</a></li>
              <li><a href="#research" className="hover:underline">Research</a></li>
            </ul>
          </div>
          {/* Sources we lean on — names the audience actually cares about. */}
          <div>
            <div
              className="text-[10px] font-bold uppercase tracking-wider mb-3"
              style={{ color: 'var(--color-ink-muted)' }}
            >
              Sources we trust
            </div>
            <ul className="space-y-2 text-xs" style={{ color: 'var(--color-ink-secondary)' }}>
              <li>FSSAI · BIS · Codex Alimentarius</li>
              <li>NDRI · ICAR-DCRC · DAHD</li>
              <li>IDF · IDFA · Journal of Dairy Science</li>
              <li>Penn State / UMN / UC Davis Extension</li>
            </ul>
          </div>
        </div>

        <div
          className="pt-6 border-t flex flex-col md:flex-row justify-between gap-2 text-xs"
          style={{ borderColor: 'var(--color-border)', color: 'var(--color-ink-muted)' }}
        >
          <div>© IIT Kharagpur · Department of Agricultural &amp; Food Engineering</div>
          <div className="font-mono">Lactara v2.1 · 9 specialists · 6 calculators</div>
        </div>
      </div>
    </footer>
  );
}

import { motion } from 'framer-motion';
import { Button } from '../primitives';
import { useT } from '../../i18n';

/**
 * Top navigation. Transparent (light text) over the hero, then morphs to
 * a solid cream bar with dark text once the page has scrolled past the
 * hero. The `scrolled` boolean comes from LandingPage's window-scroll
 * listener.
 */
export default function Nav({ scrolled, onStart }) {
  const t = useT();
  const links = [
    { href: '#about',        label: t('nav.about') },
    { href: '#journey',      label: t('nav.journey') },
    { href: '#features',     label: t('nav.specialists') },
    { href: '#how-it-works', label: t('nav.how') },
  ];

  // Foreground colors flip based on scroll: light on the dark hero,
  // ink on the cream bar after that.
  const fgPrimary   = scrolled ? 'var(--color-ink-primary)'   : '#FBF8F1';
  const fgSecondary = scrolled ? 'var(--color-ink-secondary)' : 'rgba(245, 239, 230, 0.85)';
  const fgMuted     = scrolled ? 'var(--color-ink-muted)'     : 'rgba(245, 239, 230, 0.6)';

  return (
    <motion.header
      initial={{ y: -20, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.5, ease: 'easeOut' }}
      className="fixed top-0 inset-x-0 z-50 transition-[background-color,backdrop-filter,border-color,box-shadow] duration-300"
      style={{
        backgroundColor: scrolled
          ? 'color-mix(in srgb, var(--color-bg-primary) 92%, transparent)'
          : 'transparent',
        backdropFilter: scrolled ? 'blur(14px) saturate(140%)' : 'none',
        WebkitBackdropFilter: scrolled ? 'blur(14px) saturate(140%)' : 'none',
        borderBottom: scrolled
          ? '1px solid var(--color-border)'
          : '1px solid transparent',
        boxShadow: scrolled ? 'var(--shadow-sm)' : 'none',
      }}
    >
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <a
          href="#top"
          onClick={(e) => {
            e.preventDefault();
            window.scrollTo({ top: 0, behavior: 'smooth' });
          }}
          className="flex items-center gap-3 group"
        >
          <div
            className="w-9 h-9 rounded-md flex items-center justify-center transition-colors"
            style={{
              backgroundColor: scrolled
                ? 'var(--color-brand-primary)'
                : 'rgba(212, 162, 76, 0.95)',
            }}
          >
            <span className="material-symbols-outlined text-white text-[20px]">
              agriculture
            </span>
          </div>
          <div className="flex flex-col leading-tight">
            <span
              className="font-semibold tracking-tight transition-colors"
              style={{ fontFamily: 'var(--font-display)', color: fgPrimary }}
            >
              Lactara
            </span>
            <span
              className="text-[10px] uppercase tracking-[0.18em] transition-colors"
              style={{ color: fgMuted }}
            >
              IIT KGP · AgFE
            </span>
          </div>
        </a>

        <nav className="hidden md:flex items-center gap-8">
          {links.map((l) => (
            <a
              key={l.href}
              href={l.href}
              className="text-sm font-medium transition-colors hover:opacity-100"
              style={{ color: fgSecondary }}
              onMouseEnter={(e) => (e.currentTarget.style.color = scrolled ? 'var(--color-brand-primary)' : '#E8B86D')}
              onMouseLeave={(e) => (e.currentTarget.style.color = fgSecondary)}
            >
              {l.label}
            </a>
          ))}
        </nav>

        <Button
          variant={scrolled ? 'primary' : 'accent'}
          size="md"
          onClick={onStart}
          iconRight="arrow_forward"
        >
          {t('nav.cta')}
        </Button>
      </div>
    </motion.header>
  );
}

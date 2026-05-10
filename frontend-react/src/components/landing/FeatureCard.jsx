import { motion } from 'framer-motion';
import { Button } from '../primitives';
import { getFeatureTheme } from '../../themes';

/**
 * <FeatureCard module={...} onLearnMore={} onOpen={} />
 *
 * One specialist tile on the landing page. Compact, fixed-height — the
 * rich editorial copy lives in <FeatureModal/> which the parent
 * (FeatureGrid) opens when "Learn more" is clicked. Two CTAs:
 *
 *   - "Learn more"  → opens the FeatureModal popup with full info on
 *                    what the stage is, why it matters, what the bot does,
 *                    and concrete examples of how it helps dairy farmers.
 *   - "Start chat"  → routes the user into the chat with this specialist
 *                    pinned (no manual override; goes straight to chat).
 *
 * Internal-only details (the A..I module id and corpus chunk count) are
 * deliberately NOT shown here — landing-page visitors don't care about
 * those, they only matter to the engineering audience.
 */
export default function FeatureCard({ module: m, onLearnMore, onOpen }) {
  const theme  = getFeatureTheme(m.id);
  const accent = theme.primary;

  return (
    <motion.div
      whileHover={{ y: -4 }}
      transition={{ type: 'spring', stiffness: 320, damping: 22 }}
      className="rounded-2xl border h-full flex flex-col p-6"
      style={{
        backgroundColor: 'var(--color-bg-elevated)',
        borderColor: 'var(--color-border)',
        boxShadow: 'var(--shadow-sm)',
        transition: 'border-color 240ms ease, box-shadow 240ms ease',
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.borderColor = accent;
        e.currentTarget.style.boxShadow = `0 12px 32px color-mix(in srgb, ${accent} 18%, transparent)`;
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.borderColor = 'var(--color-border)';
        e.currentTarget.style.boxShadow = 'var(--shadow-sm)';
      }}
    >
      <div className="flex items-center mb-4">
        <div
          className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0"
          style={{
            backgroundColor: `color-mix(in srgb, ${accent} 14%, transparent)`,
            color: accent,
          }}
          aria-hidden
        >
          <span className="material-symbols-outlined text-[24px]">{m.icon}</span>
        </div>
      </div>

      <h3
        className="font-semibold text-lg mb-2 leading-snug"
        style={{ fontFamily: 'var(--font-display)', color: 'var(--color-ink-primary)' }}
      >
        {m.display_name || m.title}
      </h3>
      <p
        className="text-sm mb-5 flex-1"
        style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.55 }}
      >
        {m.one_liner}
      </p>

      <div className="flex items-center gap-2">
        <Button
          variant="secondary"
          size="sm"
          onClick={() => onLearnMore?.(m)}
          iconRight="open_in_new"
          className="flex-1"
        >
          Learn more
        </Button>
        <Button
          variant="primary"
          size="sm"
          onClick={() => onOpen?.()}
          iconRight="arrow_forward"
          className="flex-1"
          style={{
            backgroundColor: accent,
            color: theme.inkOnPrimary,
          }}
        >
          Start chat
        </Button>
      </div>
    </motion.div>
  );
}

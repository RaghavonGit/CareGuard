export const prefersReducedMotion =
  typeof window !== 'undefined'
    ? window.matchMedia('(prefers-reduced-motion: reduce)').matches
    : false

const instant = { duration: 0 }

export const fadeIn = prefersReducedMotion
  ? {}
  : {
      initial: { opacity: 0 },
      animate: { opacity: 1, transition: { duration: 0.25 } },
      exit:    { opacity: 0, transition: { duration: 0.18 } },
    }

export const slideFromRight = prefersReducedMotion
  ? {}
  : {
      initial:    { x: '100%' },
      animate:    { x: 0, transition: { type: 'spring', damping: 32, stiffness: 320 } },
      exit:       { x: '100%', transition: { duration: 0.22, ease: 'easeIn' } },
    }

export const backdropFade = prefersReducedMotion
  ? {}
  : {
      initial: { opacity: 0 },
      animate: { opacity: 1, transition: { duration: 0.2 } },
      exit:    { opacity: 0, transition: { duration: 0.2 } },
    }

// Variant-based — used together on parent + children
export const listVariants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.055, delayChildren: 0.04 } },
}

export const itemVariants = {
  hidden: { opacity: 0, x: -10 },
  show:   { opacity: 1, x: 0, transition: { duration: 0.22 } },
}

export const scaleIn = prefersReducedMotion
  ? {}
  : {
      initial: { opacity: 0, scale: 0.96 },
      animate: { opacity: 1, scale: 1, transition: { duration: 0.28, ease: 'easeOut' } },
      exit:    { opacity: 0, scale: 0.96, transition: { duration: 0.18 } },
    }

export const pageSwitch = prefersReducedMotion
  ? {}
  : {
      initial:    { opacity: 0, y: 10 },
      animate:    { opacity: 1, y: 0, transition: { duration: 0.25, ease: 'easeOut' } },
      exit:       { opacity: 0, y: -8, transition: { duration: 0.18 } },
    }

export const buttonMotion = prefersReducedMotion
  ? {}
  : { whileHover: { scale: 1.02 }, whileTap: { scale: 0.97 } }

export const statCardReveal = {
  initial: { opacity: 0, y: 14 },
  animate: { opacity: 1, y: 0 },
}

// keep old names as aliases for any existing imports
export const staggerContainer = listVariants
export const rowReveal        = itemVariants

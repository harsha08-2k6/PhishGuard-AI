/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        // Primary brand & surfaces - Warm Enterprise Neutral
        brand: {
          beige: '#DDD0C8',
          graphite: '#323232',
        },
        bg: {
          primary: '#F5F1ED',      // Warm Ivory main background
          secondary: '#EAE2DC',    // Soft Taupe sidebar
          card: '#FFFCFA',         // Warm White content surface
          elevated: '#FFFFFF',     // Pure white elevated surface
        },
        // Accent colors
        accent: {
          primary: '#52776B',      // Muted Teal primary action
          secondary: '#718795',    // Dusty Blue secondary
        },
        // Semantic colors
        success: '#36745B',
        critical: '#B94F4F',
        warning: '#B77932',
        info: '#527C91',
        // Text colors
        text: {
          primary: '#323232',      // Dark Graphite
          secondary: '#77716D',    // Warm Muted Grey
          muted: '#8E8680',        // Subtle metadata grey
        },
        // Borders
        border: {
          DEFAULT: '#D8CEC7',
          subtle: '#E6DDD6',
        },
        // Danger alias for backward compatibility
        danger: '#B94F4F',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      fontSize: {
        'display-xl': ['3rem', { lineHeight: '1.1', letterSpacing: '-0.02em' }],
        'display-lg': ['2.25rem', { lineHeight: '1.2', letterSpacing: '-0.01em' }],
        'display-md': ['1.875rem', { lineHeight: '1.25', letterSpacing: '-0.01em' }],
        'display-sm': ['1.5rem', { lineHeight: '1.3', letterSpacing: '-0.005em' }],
        'heading-lg': ['1.25rem', { lineHeight: '1.4' }],
        'heading-md': ['1.125rem', { lineHeight: '1.4' }],
        'heading-sm': ['1rem', { lineHeight: '1.5' }],
        'body-lg': ['1rem', { lineHeight: '1.6' }],
        'body-md': ['0.875rem', { lineHeight: '1.6' }],
        'body-sm': ['0.8125rem', { lineHeight: '1.5' }],
        'caption': ['0.75rem', { lineHeight: '1.5' }],
        'micro': ['0.6875rem', { lineHeight: '1.4' }],
      },
      spacing: {
        'space-1': '0.25rem',  // 4px
        'space-2': '0.5rem',   // 8px
        'space-3': '0.75rem',  // 12px
        'space-4': '1rem',     // 16px
        'space-5': '1.25rem',  // 20px
        'space-6': '1.5rem',   // 24px
        'space-8': '2rem',     // 32px
        'space-10': '2.5rem',  // 40px
        'space-12': '3rem',    // 48px
        'space-16': '4rem',    // 64px
      },
      borderRadius: {
        'radius-sm': '0.375rem',   // 6px
        'radius-md': '0.5rem',     // 8px
        'radius-lg': '0.75rem',    // 12px
        'radius-xl': '1rem',       // 16px
        'radius-2xl': '1.5rem',    // 24px
      },
      boxShadow: {
        'shadow-sm': '0 1px 2px 0 rgb(0 0 0 / 0.3)',
        'shadow-md': '0 4px 6px -1px rgb(0 0 0 / 0.4), 0 2px 4px -2px rgb(0 0 0 / 0.3)',
        'shadow-lg': '0 10px 15px -3px rgb(0 0 0 / 0.4), 0 4px 6px -4px rgb(0 0 0 / 0.3)',
        'shadow-xl': '0 20px 25px -5px rgb(0 0 0 / 0.5), 0 8px 10px -6px rgb(0 0 0 / 0.4)',
      },
      transitionDuration: {
        'fast': '150ms',
        'normal': '200ms',
        'slow': '300ms',
      },
      transitionTimingFunction: {
        'ease-out-expo': 'cubic-bezier(0.16, 1, 0.3, 1)',
        'ease-spring': 'cubic-bezier(0.34, 1.56, 0.64, 1)',
      },
    },
  },
  plugins: [],
};
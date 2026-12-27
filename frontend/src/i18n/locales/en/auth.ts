import type schema from '../ru/auth'

export default {
  login: {
    tagline: 'Games and results, tracked',
    heroTitle: 'Every buy-in counts',
    heroText:
      'Record buy-ins and cash-outs right at the table — stats, ROI and tournaments add up on their own.',
    telegram: 'Sign in with Telegram',
    telegramDisabled: 'Telegram sign-in is not set up on the server.',
    howTitle: 'How does it work?',
    step1: 'Sign in with Telegram — it takes a couple of seconds.',
    step2:
      'Start a game, buy in and cash out right from your phone — or through the bot in the chat.',
    step3: 'Profit, ROI and tournaments are calculated for you.',
    noPassword: 'No password needed. You sign in with your Telegram account.',
    devTitle: 'Dev sign-in (local only)',
  },
  profile: {
    telegramId: 'Telegram ID {id}',
    logout: 'Sign out',
    logoutTitle: 'Sign out?',
    logoutText:
      'This signs you out on this device only. To come back, sign in with Telegram again.',
    logoutError: 'Could not sign out. Check your connection and try again',
  },
} satisfies typeof schema

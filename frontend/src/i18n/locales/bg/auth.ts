import type schema from '../ru/auth'

export default {
  login: {
    tagline: 'Отчет на игри и резултати',
    heroTitle: 'Всеки бай-ин се брои',
    heroText:
      'Отбелязвайте бай-ините и изходите направо на масата — статистиката, ROI и турнирите се изчисляват сами.',
    telegram: 'Вход с Telegram',
    telegramDisabled: 'Входът през Telegram не е настроен на сървъра.',
    howTitle: 'Как работи?',
    step1: 'Влезте с Telegram — отнема няколко секунди.',
    step2: 'Започнете игра, правете бай-ин и излизайте направо от телефона — или чрез бота в чата.',
    step3: 'Печалбата, ROI и турнирите се изчисляват сами.',
    noPassword: 'Не е нужна парола. Влизате с акаунта си в Telegram.',
    devTitle: 'Dev вход (само локално)',
  },
  profile: {
    telegramId: 'Telegram ID {id}',
    logout: 'Изход',
    logoutTitle: 'Изход от акаунта?',
    logoutText: 'Излизате само на това устройство. За да се върнете, влезте отново с Telegram.',
    logoutError: 'Неуспешен изход. Проверете връзката и опитайте пак',
  },
} satisfies typeof schema

export const APP_NAME = 'Poker Stats'

export function documentTitle(title: string | undefined): string {
  return title ? `${title} · ${APP_NAME}` : APP_NAME
}

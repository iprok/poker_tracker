import auth from './auth'
import club from './club'
import common from './common'
import game from './game'
import nav from './nav'
import stats from './stats'
import tournament from './tournament'

const ru = { common, nav, auth, game, tournament, stats, club }

/** Русский словарь — эталон: остальные языки обязаны повторять его ключи. */
export type MessageSchema = typeof ru
export default ru

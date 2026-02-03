import { useI18n } from 'vue-i18n'

export function useLocale() {
  const { t, locale } = useI18n()
  
  const isZh = () => locale.value === 'zh'
  
  const msg = (zhText, enText) => isZh() ? zhText : enText
  
  return { t, locale, isZh, msg }
}

import { LogoTintFilter } from './components/LogoLetter.tsx'
import { MarketApp } from './market/MarketApp.tsx'
import { StaticSection } from './sections/StaticSection.tsx'

// 표지 → 1인칭 시장(동묘 골목) → 가게 → 물건 → 사이트.
// 이전 정전기 표지 + 9 오브젝트 필드는 ?v=field 로 계속 볼 수 있다 (비교용, 실크 커버는 git 히스토리 b370e54).
const legacy = new URLSearchParams(location.search).get('v') === 'field'

export default function App() {
  return (
    <main>
      <h1 hidden>Gleora</h1>
      <LogoTintFilter />
      {legacy ? <StaticSection /> : <MarketApp />}
    </main>
  )
}

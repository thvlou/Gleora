import sample from './data/references.sample.json'

// 피쳐별 레퍼런스 사이트. ref_prototype/data-curation 의 1차 분류·검수 결과(9개 피쳐 417개)에서
// 이름을 정리해 만든다 (보류·제외 항목은 넣지 않음). 피쳐 안에서는 이름순.
export type Reference = { id: string; name: string; url: string; also: string | null }

// 실제 목록(data/references.json)은 공개 배포본에만 넣고 저장소에는 올리지 않는다 (README "레퍼런스 데이터와 저작권").
// 파일이 없으면 피쳐마다 4개씩 든 자리표시 샘플로 돈다.
const found = import.meta.glob<Record<string, Reference[]>>('./data/references.json', { eager: true, import: 'default' })

export const REFERENCES = found['./data/references.json'] ?? (sample as Record<string, Reference[]>)

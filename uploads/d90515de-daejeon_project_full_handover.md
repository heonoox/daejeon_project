# 대전광역시 대중교통 통합 관제 시뮬레이션 프로젝트 기록

> **문서 목적:** 지금까지 진행한 대전 교통·대중교통 관제 시뮬레이션
> 프로젝트의 요구사항, 개발 환경, 폴더 구조, 데이터 수집, 구현 기능,
> 문제 해결, 배포 및 운영 방법을 한 문서로 정리한 인수인계 문서다.\
> **기준일:** 2026-11-06\
> **프로젝트 경로:** `C:\Users\hunwo\Desktop\daejeon_project`\
> **배포 주소:** https://daejeon-project.vercel.app\
> **GitHub 저장소:** `heonoox/daejeon_project`

------------------------------------------------------------------------

## 1. 프로젝트 개요

### 1.1 프로젝트 목적

대전광역시의 도로·대중교통 정보를 하나의 지도 화면에 통합해 보여주는
**대전광역시 대중교통 통합 관제 시스템 시뮬레이션**을 개발한다.

단순한 지도 표시가 아니라 다음 요소를 하나의 지도에서 함께 확인하고
제어하는 것이 목표다.

-   대전시 도로망
-   보도와 자전거도로
-   교통 신호등
-   버스 정류장 및 대중교통 관련 시설
-   철도·도시철도·트램 노선
-   건물과 수계 등 주변 지도 요소
-   도로 위를 움직이는 차량 시각화
-   도로별 교통량·속도·소통 상태를 표시할 수 있는 교통 데이터
-   관제센터 형태의 대시보드와 레이어 표시 제어

사용자는 **SUMO를 사용하지 않는 방향**을 원했다. 따라서 현재 차량
움직임은 실제 미시 교통 시뮬레이터가 아니라 지도 위에서 차량 아이콘을
이동시키는 시각화 수준이다. 실제 차량 간격, 신호 주기, 교차로 대기행렬,
교통류 계산까지 구현된 상태로 간주하면 안 된다.

### 1.2 개발 방향

-   React + Vite 기반 웹 프론트엔드
-   Leaflet 및 React-Leaflet 지도
-   OpenStreetMap 기반 공간 데이터
-   대전광역시 공공데이터포털 API 데이터
-   GeoJSON 및 JSON 정적 데이터 파일
-   GitHub를 통한 소스 관리
-   Vercel을 통한 웹 배포
-   데스크톱과 노트북 사이에서 GitHub Desktop으로 작업 동기화

### 1.3 현재 진행 상태

  항목                           상태
  ------------------------------ ---------------------------------------------------
  React + Vite 프로젝트          구성됨
  Leaflet / React-Leaflet        설치 완료
  대전 OSM 지도 데이터           수집 및 배치 완료
  대전 공식 신호등 데이터        수집 완료
  대전 도로소통정보 API 데이터   전체 14,452건 수집 완료
  OSM 도로와 교통 링크 매칭      조사 중, 이름 일치만으로는 불충분
  지도 레이어별 표시 제어        구현된 버전 제공됨
  차량 아이콘 이동 시각화        구현된 버전 제공됨
  GitHub 저장소                  생성 및 로컬 저장소 연결 완료
  Vercel 배포                    Production 배포 성공
  노트북 동기화                  GitHub Desktop Clone/Pull/Push 방식으로 사용 가능

------------------------------------------------------------------------

## 2. 개발 환경

### 2.1 PC 사양

  항목                   환경
  ---------------------- ----------------------------
  운영체제               Windows
  CPU                    Intel Core i7-14700K
  GPU                    NVIDIA GeForce RTX 4070 Ti
  RAM                    32GB
  에디터                 Visual Studio Code
  런타임                 Node.js
  프론트엔드 개발 서버   Vite
  로컬 주소              `http://localhost:5173`

### 2.2 프로젝트 경로

``` text
C:\Users\hunwo\Desktop\daejeon_project
```

### 2.3 사용 기술

  기술              용도
  ----------------- ------------------------------------
  React             사용자 인터페이스
  React DOM         브라우저 렌더링
  Vite              개발 서버 및 빌드
  Leaflet           지도 렌더링
  React-Leaflet     React에서 Leaflet 사용
  OpenStreetMap     기본 지도 타일 및 지도 데이터 출처
  GeoJSON           도로·신호등 등 공간 데이터 형식
  JSON              교통정보 및 수집 결과 저장
  fast-xml-parser   공공데이터 XML 응답 파싱
  Git / GitHub      소스 버전 관리 및 원격 저장
  GitHub Desktop    GUI 기반 Git 관리
  Vercel            정적 웹사이트 호스팅 및 자동 배포

설치 과정에서 다음 명령을 실행했고 설치가 성공했다.

``` bash
npm install leaflet react-leaflet
```

공공데이터 XML 파싱을 위해 `fast-xml-parser`도 설치해 사용했다.

------------------------------------------------------------------------

## 3. 프로젝트 폴더 구조

아래는 대화 중 확인된 프로젝트 구조를 기준으로 한 구조다. 실제 작업
과정에서 일부 파일은 추가·삭제·변경되었을 수 있으므로 VS Code의 현재
탐색기와 대조해야 한다.

``` text
daejeon_project/
├── node_modules/
├── public/
│   └── data/
│       ├── daejeon_map.geojson
│       ├── daejeon_official_signals.geojson
│       ├── daejeon_official_signals_raw.json
│       └── traffic/
│           ├── road_traffic.json
│           ├── road_traffic_report.json
│           └── osm_traffic_inspection.json
├── src/
│   ├── components/
│   │   └── TransitMap.jsx
│   ├── App.jsx
│   ├── app.css
│   ├── index.css
│   ├── main.jsx
│   └── ...
├── .env
├── .gitignore
├── download_signals.cjs
├── download_traffic.cjs
├── inspect_traffic.cjs
├── index.html
├── package.json
└── vite.config.js
```

### 3.1 주요 폴더와 파일 설명

#### `public/data/`

브라우저에서 정적 파일로 읽을 수 있는 지도 및 교통 데이터 저장 위치다.
Vite에서 `public` 아래 파일은 배포 결과에서도 공개 경로로 제공된다.

-   `daejeon_map.geojson`\
    대전 주변 OSM 추출 데이터. 도로, 건물, 철도, 정류장, 보도 등 여러
    공간 객체가 포함된다.
-   `daejeon_official_signals.geojson`\
    대전광역시 공식 신호등 API에서 좌표가 확인된 신호등을 GeoJSON으로
    변환한 파일.
-   `daejeon_official_signals_raw.json`\
    공식 신호등 API 원본 수집 결과.
-   `traffic/road_traffic.json`\
    대전 도로소통정보 API에서 수집한 전체 링크별 교통정보.
-   `traffic/road_traffic_report.json`\
    교통정보 수집 건수, 중복, 누락 등을 점검한 결과.
-   `traffic/osm_traffic_inspection.json`\
    OSM 도로와 교통정보 API 도로명 매칭을 분석한 결과.

#### `src/components/TransitMap.jsx`

지도 화면을 담당하는 컴포넌트다. 대화 중 제공된 구현 버전에는 다음
기능이 포함되어 있다.

-   Leaflet 지도 생성
-   OSM GeoJSON 로딩
-   도로 종류별 레이어 분리
-   공식 신호등 및 OSM 신호등 표시
-   트램·철도·도시철도 관련 선형 표시
-   버스 정류장 등 대중교통 관련 객체 표시
-   건물·수계 표시
-   차량 아이콘 이동 시각화
-   레이어별 체크박스 및 전체 켜기/끄기

#### `src/App.jsx`

앱 전체 레이아웃 및 관제 화면의 상위 구성 요소다. 지도 컴포넌트와 관제
패널 등을 배치한다.

#### `src/app.css`

관제센터 화면의 레이아웃과 시각 스타일을 담당한다. 다크 테마, 패널 배치,
지도 주변 UI, 반응형 배치 등이 포함되는 구조다.

#### `src/index.css`

전역 기본 스타일을 담당한다.

#### `src/main.jsx`

React 앱을 브라우저 DOM에 연결하는 시작점이다.

#### `download_signals.cjs`

대전광역시 공식 신호등 API를 호출하고 응답을 파싱해 원본 JSON과
GeoJSON을 저장하는 Node.js 스크립트다.

#### `download_traffic.cjs`

대전 도로소통정보 API의 전체 페이지를 수집하고 XML을 파싱해
`road_traffic.json` 및 수집 보고서를 저장하는 스크립트다.

#### `inspect_traffic.cjs`

OSM 도로와 교통정보 API 도로명을 비교하고 길이·도로 종류·일치율 등을
분석하는 스크립트다.

#### `.env`

공공데이터 API 인증키 등 비밀값을 로컬에서 보관한다. **GitHub에 올리거나
`public` 폴더에 두면 안 된다.**

#### `package.json`

프로젝트 의존성 및 `dev`, `build` 등 npm 명령을 정의한다.

#### `vite.config.js`

Vite 개발·빌드 설정 파일이다.

------------------------------------------------------------------------

## 4. 지도 데이터: OpenStreetMap

### 4.1 데이터 출처와 수집 파일

OSM 데이터는 BBBike Extract에서 대전 주변 범위를 추출한 GeoJSON을
사용했다.

원본 이름:

``` text
planet_127.161,36.161_127.618,36.534.osm.geojson
```

프로젝트에서는 다음 경로로 배치했다.

``` text
public/data/daejeon_map.geojson
```

### 4.2 데이터 범위

지도 데이터 추출 범위는 대략 다음과 같다.

-   경도: 127.161 \~ 127.618
-   위도: 36.161 \~ 36.534

지도 중심 좌표:

``` js
const MAP_CENTER = [36.3504, 127.3845];
```

지도 경계:

``` js
const MAP_BOUNDS = [
  [36.15, 127.15],
  [36.55, 127.63],
];
```

### 4.3 데이터 규모

전체 GeoJSON 객체 수:

  종류                개수
  -------------- ---------
  전체 객체        202,339
  Point             26,545
  LineString       122,072
  MultiPolygon      53,722

파일 크기는 약 72MB(비압축 기준), 압축 기준 약 12MB로 확인됐다. 파일
크기는 추출·저장 상태에 따라 달라질 수 있다.

### 4.4 주요 태그

OSM 데이터에서 확인된 주요 태그 수는 다음과 같다.

  태그           객체 수
  ------------ ---------
  `highway`       75,936
  `name`          19,364
  `name:ko`       18,063
  `surface`       12,663
  `footway`        8,793
  `oneway`         8,739
  `service`        7,553
  `crossing`       7,282
  `ref`            6,313
  `maxspeed`       3,359
  `railway`        1,622

### 4.5 도로 종류 통계

도로 선형을 대상으로 분석한 결과의 주요 `highway` 분류:

  분류                   개수
  ------------------ --------
  `residential`        11,378
  `tertiary`            3,237
  `primary`             1,592
  `secondary`           1,645
  `service`            13,245
  `unclassified`        1,390
  `living_street`       2,338
  `cycleway`            1,422
  `track`               5,806
  `motorway`              553
  `motorway_link`         321
  `primary_link`          541
  `secondary_link`        294
  `trunk`                 658
  `trunk_link`            521
  `tertiary_link`         445
  `path`                7,236
  `footway`            12,991
  `pedestrian`            165
  `steps`                 682
  `busway`                 89

이 수치는 조사 스크립트가 추출한 시점의 결과이며, OSM 원본 갱신이나 추출
범위에 따라 바뀔 수 있다.

------------------------------------------------------------------------

## 5. 공식 신호등 데이터

### 5.1 API 정보

-   데이터 이름: `대전광역시_신호등조회서비스`
-   제공처: 공공데이터포털 / 대전광역시
-   REST Endpoint:

``` text
https://apis.data.go.kr/6300000/GetTrsnListService1
```

-   상세 조회 경로:

``` text
/getTrsnList1
```

응답은 JSON 및 XML 형식으로 제공된다. API 설명에는 위도·경도, 도로명
주소, 신호등 분류·색상, 신호 시스템, 운영 방식 등의 정보가 포함된다.

### 5.2 수집 결과

  항목                           건수
  -------------------------- --------
  원본 수집 객체               20,149
  좌표 확인 객체               20,132
  은행동 근사 범위 내 객체        433

은행동 433개는 실제 행정동 경계를 사용한 공식 통계가 아니라 좌표 범위로
확인한 결과다.

생성 파일:

``` text
public/data/daejeon_official_signals_raw.json
public/data/daejeon_official_signals.geojson
```

사용자는 지도에서 신호등이 모두 표시되는 것을 확인했다.

### 5.3 OSM 신호등과 공식 데이터 통합

OSM에는 신호등으로 분류된 Point 객체가 일부 포함돼 있었지만, 사용자가
확인한 지도에서 은행동 등 일부 구역의 신호등이 충분히 표시되지 않았다.

공식 신호등 API 데이터를 별도 GeoJSON 레이어로 추가해 해결했다.

구현 방향:

1.  공식 신호등 GeoJSON을 우선 표시한다.
2.  OSM의 `highway=traffic_signals` 등 신호등 Point를 추가한다.
3.  좌표를 소수점 6자리 기준으로 반올림해 중복을 제거한다.
4.  지도 범위 안의 객체만 표시한다.

공식 신호등과 OSM 신호등을 합친 레이어를 사용한다.

### 5.4 보안 주의

공공데이터 API 인증키가 대화에 노출된 적이 있다. 해당 키는 문서나 코드에
다시 기재하지 않는다. 가능한 경우 공공데이터포털에서 키를 재발급하거나
폐기하고 새 키를 사용한다.

인증키는 `.env`에만 저장하며 GitHub에 커밋하지 않는다. 브라우저에서
실행되는 프론트엔드 코드에 비밀 API 키를 직접 넣지 않는다.

------------------------------------------------------------------------

## 6. 도로소통정보 데이터

### 6.1 API 정보

-   데이터 이름: `대전광역시_대전교통정보 서비스`
-   제공처: 공공데이터포털 / 대전광역시
-   승인 상태: 승인됨
-   이용 기간: 2026-11-04 \~ 2028-11-04
-   일일 트래픽 한도: 10,000회
-   Endpoint:

``` text
https://apis.data.go.kr/6300000/rest
```

전체 도로소통정보:

``` text
/getTrafficInfoAll
```

링크별 도로소통정보:

``` text
/getTrafficInfo
```

응답 형식은 XML이다.

### 6.2 요청 파라미터

전체 도로소통정보 조회:

-   `serviceKey`
-   `pageNo`
-   `numOfRows`

링크별 도로소통정보 조회에는 위 파라미터에 더해 `linkId`가 사용된다.

### 6.3 응답 필드

실제 XML 응답에서 확인한 주요 필드:

  필드              의미
  ----------------- ------------------------------
  `linkID`          도로 링크 ID
  `linkLength`      링크 길이로 보이는 값
  `roadName`        도로명
  `speed`           속도 값
  `travelT`         통행시간으로 보이는 값
  `congestion`      소통 등급 코드
  `startNodeId`     시작 노드 ID
  `endNodeID`       종료 노드 ID
  `startNodeName`   시작 노드명
  `endNodeName`     종료 노드명
  `linkSqc`         링크 순번 관련 필드
  `linkCount`       링크 전체 개수
  `udType`          방향 구분 코드로 보이는 필드

`congestion`, `udType`, `speed`, `travelT`의 정확한 코드·단위 의미는
공식 API 상세 명세를 확인한 뒤 적용해야 한다. 코드값을 임의로 해석하면
안 된다.

### 6.4 수집 결과

전체 페이지를 순회해 다음과 같이 수집했다.

  항목                 결과
  ---------------- --------
  API 전체 개수      14,452
  실제 수집 개수     14,452
  고유 링크 ID       14,452
  중복 링크 ID            0
  속도 누락               9
  소통 등급 누락          9

속도·통행시간·소통등급이 비어 있는 9개 레코드는 `null`로 유지한다.
누락값을 0으로 바꾸면 실제 정체나 정지 상태로 오인할 수 있다.

생성 파일:

``` text
public/data/traffic/road_traffic.json
public/data/traffic/road_traffic_report.json
```

`road_traffic.json`은 다음과 같은 최상위 구조를 가진다.

``` json
{
  "metadata": {},
  "records": []
}
```

따라서 Node.js에서 레코드를 검색할 때 최상위 객체에 바로 `.find()`를
호출하지 않고 `data.records.find(...)` 형태로 접근해야 한다.

### 6.5 XML 파싱 오류와 해결

초기 파서에서 API 응답의 `resultCode`가 문자열 `"00"`이 아니라 숫자
`0`으로 파싱되는 문제가 있었다.

기존의 문자열 `"00"` 비교만으로는 정상 응답을 오류로 판정할 수 있었다.

해결 방식:

``` js
const resultCode = String(header.resultCode ?? "").padStart(2, "0");

if (resultCode !== "00") {
  // 오류 처리
}
```

이후 전체 14,452건 수집에 성공했다.

------------------------------------------------------------------------

## 7. 교통정보 링크와 OSM 도로 매칭 조사

### 7.1 조사 목적

도로소통정보 API의 링크별 속도·소통 정보를 지도 위 실제 도로 선형에
표시하려면, API의 `linkID`와 지도 선형의 위치를 연결해야 한다.

문제는 도로소통정보 API 레코드에 좌표가 없고, OSM의 도로 객체와 동일한
링크 ID가 확인되지 않았다는 점이다.

### 7.2 OSM 도로명 매칭 조사

`inspect_traffic.cjs`에서 OSM의 `highway` 선형 객체를 추출하고 도로명을
정규화해 API `roadName`과 비교했다.

조사 결과:

  항목                      결과
  -------------------- ---------
  OSM 전체 객체          202,339
  OSM 도로 선형 객체      66,863
  교통정보 링크           14,452
  도로명 정확 일치         6,126
  일치하지 않은 이름       8,326
  이름 일치율             42.39%

교통정보 링크 길이 통계:

  항목                   값
  ------ ------------------
  최소             약 9.49m
  최대        약 12,347.07m
  평균           약 444.73m
  총합     약 6,427,182.64m

OSM 도로 선형 길이 통계:

  항목                    값
  ------ -------------------
  최소              약 0.45m
  최대         약 14,801.33m
  평균            약 191.14m
  총합     약 12,780,269.69m

### 7.3 이름만으로 연결하면 안 되는 이유

예를 들어 `대전로`처럼 같은 도로명이 여러 개의 OSM 객체에 반복해서
존재한다. 이름 일치만으로는 특정 교통정보 링크가 어느 도로 선형인지 알
수 없다.

또한 교통정보 API에는 `일반국도1호선`, `지방도691호선`,
`국가지원지방도96호선` 등 도로명 표기 방식이 다양하고, OSM의 `name`,
`name:ko`, `ref` 표기와 일치하지 않는 경우가 있다.

따라서 42.39%의 이름 일치율을 실제 위치 매칭 성공률로 해석하면 안 된다.

### 7.4 ITS_LINK ArcGIS 후보 조사

다음 ArcGIS Feature Service를 후보로 확인했다.

``` text
https://portal.esrikr.com/arcgis/rest/services/Hosted/ITS_LINK/FeatureServer/0
```

확인된 레이어:

-   이름: `ITS_LINK_도시부`
-   Geometry: Polyline
-   좌표계: EPSG:5179
-   `link_id`: 링크 ID
-   `f_node`: 시작 노드
-   `t_node`: 종료 노드
-   `lanes`: 차로 수
-   `road_rank`: 도로 등급
-   `road_type`: 도로 종류
-   `road_no`: 도로 번호
-   `road_name`: 도로명
-   `road_use`: 도로 용도
-   `multi_link`: 멀티 링크 관련 값
-   `connect`: 연결 정보
-   `max_spd`: 제한속도 관련 값
-   `rest_veh`: 차량 관련 값
-   `c_its`: ITS 관련 값
-   `length`: 길이
-   `속도`: 실시간 속도로 보이는 필드
-   `created_date`
-   `SHAPE__Length`

`link_id='1830003501'` 조회는 결과가 없었다. `road_name='대전로'`
검색에서는 여러 링크가 반환됐지만, 교통정보 API 링크와 동일하다고
확인되지 않았다.

교통정보 API의 한 레코드에서 확인한 노드 값:

-   `startNodeId`: `1830001401`
-   `endNodeID`: `1830001400`
-   `endNodeName`: `구도교`
-   `travelT`: `28`
-   `congestion`: `1`
-   `linkSqc`: `16`
-   `udType`: `2`

해당 노드 ID의 정방향·역방향 쌍으로 ITS_LINK를 조회했을 때도 일치하는
결과가 나오지 않았다. 따라서 노드 ID 일부가 비슷하다는 이유만으로 두
네트워크가 같은 체계라고 가정하면 안 된다.

### 7.5 매칭의 다음 과제

정확한 매칭을 위해서는 다음 중 하나가 필요하다.

1.  대전 교통정보 API 링크 ID와 동일한 링크 ID를 가진 공식 도로 네트워크
    데이터
2.  교통정보 API 링크별 좌표 또는 형상 제공
3.  노드 ID 체계가 동일하다는 공식 문서와 노드 연결 데이터
4.  도로명뿐 아니라 시작·종료 노드, 방향, 길이, 공간적 근접성을 함께
    쓰는 검증 절차

현재 확보된 자료만으로 모든 교통정보 링크를 OSM 도로 선형에 정확하게
붙였다고 말할 수 없다.

------------------------------------------------------------------------

## 8. 지도 화면과 레이어 구성

### 8.1 지도 기본값

지도 중심:

``` js
const MAP_CENTER = [36.3504, 127.3845];
```

지도 범위:

``` js
const MAP_BOUNDS = [
  [36.15, 127.15],
  [36.55, 127.63],
];
```

### 8.2 레이어별 표시 제어

`TransitMap.jsx`에 제공된 구현 버전에서는 지도 요소를 개별 레이어로 켜고
끌 수 있도록 구성했다.

  레이어            표시 내용
  ----------------- ------------------------------------------
  `motorway`        고속도로
  `majorRoad`       주요 간선도로
  `secondaryRoad`   보조 간선도로
  `localRoad`       생활도로·기타 도로
  `footway`         보도·보행로
  `cycleway`        자전거도로
  `busway`          버스전용도로 관련 객체
  `subway`          지하철·도시철도 관련 선형
  `tram`            트램 선형
  `railway`         일반 철도 등 철도 선형
  `signals`         공식 신호등 + OSM 신호등
  `busStops`        버스 정류장 등 대중교통 정류장 관련 객체
  `buildings`       건물
  `waterways`       하천·수계
  `cars`            움직이는 차량 아이콘

레이어 패널에는 개별 체크박스뿐 아니라 전체 켜기·끄기 기능이 포함된
버전이 제공됐다.

### 8.3 트램 표시

트램은 민트색으로 표시하는 요구가 있었다.

트램 감지 조건은 다음 태그를 포함하도록 확장했다.

-   `railway=tram`
-   `railway=light_rail`
-   `tram=yes`
-   `route=tram`
-   `construction=tram`
-   `construction:railway=tram`
-   `proposed=tram`
-   `proposed:railway=tram`

트램 선은 어두운 녹색 계열의 외곽/글로우 선을 아래에 그리고, 그 위에
민트색 본선을 그리는 방식으로 시인성을 높였다.

주의: `railway=light_rail`은 지역 데이터의 태그 사용 방식에 따라 트램과
경전철의 분류가 다를 수 있으므로 실제 노선 데이터 검증이 필요하다.

### 8.4 지도 레이어 순서

제공된 코드 버전에서 사용한 Leaflet pane z-index는 다음과 같다.

  Pane          z-index
  ----------- ---------
  roads             410
  waterways         420
  railway           430
  subway            440
  tram glow         449
  tram              450
  buildings         455
  busStops          460
  signals           650
  cars              700

신호등과 차량이 도로 선형이나 건물 아래에 가려지지 않도록 높은 z-index를
사용한다.

### 8.5 건물 표시

건물 레이어는 지도 확대 수준이 충분히 높을 때만 표시하도록 한 버전이
제공됐다. 기준은 줌 레벨 15 이상이다. 이는 대량의 건물 폴리곤을 축소
상태에서 모두 렌더링하는 부담을 줄이기 위한 것이다.

### 8.6 차량 시각화의 현재 한계

차량은 OSM 도로 LineString 중 일부를 선택해 약 45개의 자동차
이모지/아이콘이 이동하도록 한 시각화 버전이 제공됐다.

이는 다음을 구현한 것이 아니다.

-   실제 차량 위치 데이터
-   실제 차량 수요/교통량 기반 생성
-   신호등에 따른 정지·출발
-   교차로 충돌 방지
-   차로별 주행
-   차량 간 거리 및 속도 제어
-   실제 대전 도로의 실시간 차량 추적

현재는 지도에서 움직임을 보여주는 데모 성격이다. 실제 교통
시뮬레이션으로 확장하려면 도로 그래프, 링크별 속도, 신호 주기, 경로
탐색, 차량 상태 모델이 추가돼야 한다.

------------------------------------------------------------------------

## 9. 공공데이터 API 키와 환경변수 보안

### 9.1 `.env` 사용

공공데이터 API 인증키는 프로젝트 루트의 `.env` 파일에 보관한다.

예시 형식(실제 키 값은 넣지 말 것):

``` env
DATA_GO_KR_SERVICE_KEY=발급받은_인증키
DATA_GO_KR_TRAFFIC_SERVICE_KEY=교통정보_API_인증키
```

`download_traffic.cjs`는 다음 두 환경변수 중 하나를 사용할 수 있도록
작성된 버전이다.

-   `DATA_GO_KR_TRAFFIC_SERVICE_KEY`
-   `DATA_GO_KR_SERVICE_KEY`

실제 API가 별도 키를 요구하면 해당 키를 환경변수로 분리한다.

### 9.2 `.gitignore`

프로젝트 루트의 `.gitignore`에 다음 규칙을 둔다.

``` gitignore
node_modules/
dist/
.env
.env.*
!.env.example
.vercel/
*.log
.DS_Store
```

의미:

-   `node_modules/`: 설치된 패키지 폴더 제외
-   `dist/`: 빌드 산출물 제외
-   `.env`, `.env.*`: 비밀 환경변수 파일 제외
-   `!.env.example`: 실제 키가 없는 예시 파일은 저장소에 포함 가능
-   `.vercel/`: Vercel 로컬 설정 제외
-   로그와 macOS 메타데이터 제외

### 9.3 이미 노출된 키

대화 중 공공데이터 API 키가 채팅에 붙여넣어진 적이 있다. 따라서 해당
키는 노출된 것으로 간주하고 재발급/폐기를 권장한다.

키가 과거 Git 커밋에 들어갔다면 `.gitignore`에 추가하는 것만으로 과거
기록에서 제거되지는 않는다. 키를 재발급하고, 새 키는 `.env`에만
저장한다.

### 9.4 브라우저 코드와 API 키

Vite의 브라우저 코드에 비밀 API 키를 넣으면 빌드된 JavaScript에서 키가
노출될 수 있다.

현재 방식처럼 로컬 Node 스크립트로 데이터를 수집하고 정적
JSON/GeoJSON으로 저장하는 방식은 API 키를 프론트엔드에 넣지 않는다는
장점이 있다.

다만 `public/data/`에 있는 JSON/GeoJSON은 웹에 공개되는 파일이다.
공개되어도 되는 교통·지도 데이터만 둔다.

------------------------------------------------------------------------

## 10. 로컬에서 프로젝트 실행 및 데이터 수집

### 10.1 개발 서버 실행

프로젝트 루트에서:

``` bash
npm install
npm run dev
```

기본 로컬 주소:

``` text
http://localhost:5173
```

### 10.2 프로덕션 빌드 검사

``` bash
npm run build
```

Vite 빌드 결과는 기본적으로 `dist/`에 생성된다.

### 10.3 신호등 데이터 재수집

프로젝트 루트에서:

``` bash
node download_signals.cjs
```

완료되면 다음 파일을 확인한다.

``` text
public/data/daejeon_official_signals_raw.json
public/data/daejeon_official_signals.geojson
```

### 10.4 도로소통정보 재수집

``` bash
node download_traffic.cjs
```

완료되면 다음 파일을 확인한다.

``` text
public/data/traffic/road_traffic.json
public/data/traffic/road_traffic_report.json
```

### 10.5 OSM과 교통정보 비교 검사

``` bash
node inspect_traffic.cjs
```

분석 결과:

``` text
public/data/traffic/osm_traffic_inspection.json
```

이 스크립트들은 데이터 수집·점검용이며, 웹사이트가 배포된 뒤 자동으로
주기 실행되는 서버 작업이라고 간주하면 안 된다. 별도의 스케줄러나 서버
측 작업을 구성하지 않았다면 새 데이터를 받으려면 로컬에서 스크립트를
다시 실행하고 결과 파일을 커밋·푸시해야 한다.

------------------------------------------------------------------------

## 11. GitHub 저장소 설정 및 동기화

### 11.1 원격 저장소

-   GitHub 사용자/조직 경로: `heonoox`
-   저장소 이름: `daejeon_project`
-   브랜치: `main`
-   프로젝트는 GitHub Desktop에서 로컬 저장소로 등록했고 GitHub에
    Publish했다.

### 11.2 GitHub Desktop으로 작업하는 방법

데스크톱에서 수정 후:

1.  VS Code에서 코드 또는 데이터를 수정한다.
2.  GitHub Desktop을 연다.
3.  변경 파일 목록을 확인한다.
4.  왼쪽 아래 Summary에 변경 요약을 적는다.
5.  `Commit to main`을 누른다.
6.  `Push origin`을 눌러 GitHub에 올린다.

노트북에서 작업할 때:

1.  GitHub Desktop 설치
2.  GitHub 계정 로그인
3.  `heonoox/daejeon_project` 저장소 Clone
4.  작업 시작 전에 `Pull origin`
5.  VS Code에서 수정
6.  Commit
7.  Push origin

같은 파일을 데스크톱과 노트북에서 동시에 수정하지 않는 것이 좋다. 한
기기에서 Push한 뒤 다른 기기에서 Pull하고 작업한다.

### 11.3 Commit Summary 예시

대화 중 빈 Python 백엔드 파일/폴더를 정리하면서 다음 Summary를
사용하도록 안내했다.

``` text
Remove empty Python backend
```

------------------------------------------------------------------------

## 12. Vercel 배포

### 12.1 배포 서비스

-   호스팅: Vercel
-   팀: `daejeon_tram`
-   플랜: Hobby
-   프로젝트명: `daejeon-project`
-   GitHub 저장소: `heonoox/daejeon_project`
-   배포 브랜치: `main`
-   프레임워크: Vite
-   Root Directory: `./`

### 12.2 실제 배포 주소

``` text
https://daejeon-project.vercel.app
```

2026-11-06 기준 Production 배포 성공 메시지를 확인했다. 배포 작업은 약
12초 만에 완료됐다고 표시됐다.

### 12.3 Vercel 빌드 설정

  설정               값
  ------------------ -----------------
  Framework Preset   Vite
  Root Directory     `./`
  Build Command      `npm run build`
  Output Directory   `dist`
  Install Command    `npm install`

### 12.4 멀티 서비스 자동 감지 이슈

Vercel 최초 Import 화면에서 다음을 감지했다.

-   프로젝트 루트 Vite 앱
-   `src/backend`의 Python
-   `/api` 경로 관련 감지 항목

Vercel은 `Import multi-service project`와 `vercel.json`을 제안했다.
하지만 Python 백엔드는 사용자가 만든 `services/data_loader.py` 파일만
있었고, 사용자가 확인한 바로는 파일 내용이 비어 있었다.

따라서 멀티 서비스 구성을 만들지 않고, 빈 Python 백엔드 폴더/파일을
정리하는 방향으로 진행했다. 이후 Vercel Import 화면에서 Vite 단독
프로젝트 설정 화면이 표시됐고, 그 설정으로 배포를 완료했다.

### 12.5 자동 배포

GitHub 저장소와 Vercel 프로젝트가 연결되어 있으므로, `main` 브랜치에
Push하면 Vercel이 새 빌드를 실행하고 Production 사이트를 갱신한다.

일반적인 업데이트 순서:

``` text
코드 수정
  ↓
GitHub Desktop에서 Commit
  ↓
Push origin
  ↓
GitHub main 브랜치 갱신
  ↓
Vercel 자동 빌드 및 배포
  ↓
https://daejeon-project.vercel.app 업데이트
```

### 12.6 PC를 꺼도 접속되는가?

가능하다. Vercel에 배포된 정적 사이트는 개발자의 PC가 아니라 Vercel
인프라에서 제공된다.

따라서 다음은 서로 별개다.

-   웹사이트 접속: 개인 PC가 꺼져도 가능
-   VS Code 실행: 웹사이트 접속에 필요하지 않음
-   코드 수정: 개발 PC 또는 노트북에서 작업해야 함
-   사이트 업데이트: 변경 사항을 GitHub에 Push해야 자동 배포됨
-   새 교통 데이터 수집: 별도 자동화/서버를 만들지 않았다면 수집
    스크립트를 실행해야 함

### 12.7 무료 플랜 주의사항

현재 사용 중인 Vercel Hobby는 무료 플랜이며, 일정 기간 뒤 자동으로 유료
전환되는 체험판이 아니다.

다만 다음 사항을 주의한다.

-   Hobby 플랜은 개인적·비상업적 용도 조건이 적용된다.
-   사용량 및 기능별 제한이 있다.
-   100% 가동 시간을 보장하는 SLA로 간주하면 안 된다.
-   상업적·기관 공식 운영 등 사용 목적이 바뀌면 요금제 조건을 다시
    확인해야 한다.
-   무료 사용량을 초과하면 기능 제한 또는 사용량 리셋까지 대기 등이
    발생할 수 있다.

공식 문서: - Vercel 가격: https://vercel.com/pricing - Vercel Hobby:
https://vercel.com/docs/plans/hobby - Vercel Git 배포:
https://vercel.com/docs/deployments/git

------------------------------------------------------------------------

## 13. 용량과 배포 관련 주의

`daejeon_map.geojson`은 약 72MB로 확인됐다.

대화 중 확인한 일반적인 제한:

-   GitHub 단일 파일 권장/제한 기준: 100MB
-   Vercel Hobby의 정적 파일 업로드 관련 제한: 약 100MB

현재 파일은 해당 기준 아래지만 크기가 큰 편이다. 파일이 더 커지면 GitHub
Push나 Vercel 배포가 실패하거나 느려질 수 있다.

향후 데이터가 커지면 다음을 고려한다.

-   GeoJSON에서 불필요한 태그 제거
-   지도 범위 또는 데이터 범위 분할
-   도로·건물·철도 등 레이어별 파일 분리
-   압축/간소화된 GeoJSON 사용
-   별도 오브젝트 스토리지 사용

단, 현재 파일을 임의로 분할하거나 옮기면 프론트엔드의 데이터 경로도 함께
바꿔야 한다.

------------------------------------------------------------------------

## 14. 대화 중 해결한 문제와 결정 사항

### 14.1 지도 화면이 글자처럼 나열되고 지도가 보이지 않음

초기 작업에서 지도 대신 텍스트가 나열되는 문제가 있었다. 당시 CSS 파일
적용 여부와 파일 위치를 점검하도록 안내했다.

관련 파일: - `src/App.jsx` - `src/app.css` - `src/index.css` -
`src/main.jsx`

### 14.2 신호등이 일부 지역에서 표시되지 않음

OSM 신호등 데이터만으로는 부족했다. 대전광역시 공식 신호등 API를 수집해
GeoJSON 레이어로 추가했고, 사용자가 신호등이 모두 표시되는 것을
확인했다.

### 14.3 XML 응답의 resultCode가 `"00"`이 아니라 `0`으로 파싱됨

`String(...).padStart(2, "0")`로 문자열 정규화 후 검사하도록 수정했다.
전체 14,452건 수집 성공.

### 14.4 도로명 일치만으로 링크를 지도에 연결할 수 없음

OSM과 교통정보 API의 이름 일치율은 42.39%였다. 같은 도로명에 여러 도로
객체가 있고, ID 체계도 확인되지 않아 도로명만으로 링크를 연결하지 않기로
했다.

### 14.5 Vercel이 Python 백엔드를 자동 감지함

빈 `data_loader.py`가 포함된 `src/backend` 때문에 Python 서비스로
감지됐다. 실제 백엔드 기능이 없음을 확인한 뒤 빈 백엔드 구성을 정리하고
Vite 단독 프로젝트로 Import 및 배포했다.

### 14.6 PC를 종료하면 사이트가 꺼지는지 질문

Vercel 배포 사이트는 원격 호스팅이므로 개발 PC를 종료해도 접속할 수
있음을 확인했다.

------------------------------------------------------------------------

## 15. 현재 알려진 한계와 미완성 작업

현재 배포 성공은 **웹 프론트엔드가 Vercel에 배포되었다는 뜻**이다. 모든
관제 기능이 완성되었다는 뜻은 아니다.

남은 확인·개발 항목:

1.  배포 URL에서 지도가 정상적으로 뜨는지 확인
2.  공식 신호등 GeoJSON이 배포 환경에서도 표시되는지 확인
3.  OSM GeoJSON 로딩 시간 및 모바일 성능 확인
4.  레이어 체크박스가 각 레이어를 정확히 켜고 끄는지 확인
5.  트램 노선이 올바른 선형으로 분류되는지 검증
6.  버스 정류장·철도·건물·수계 분류의 정확도 확인
7.  교통정보 API 링크와 실제 도로 선형의 정확한 매칭
8.  API 속도·소통등급 코드 및 단위의 공식 정의 확인
9.  차량 움직임을 실제 도로 그래프 기반으로 개선
10. 실제 신호 주기 및 교차로 동작 모델 개발
11. 데이터 갱신을 자동화하려면 서버 측 작업 또는 스케줄러 구성
12. 노트북에서 GitHub Clone/Pull/Push 테스트
13. Vercel 배포 후 실제 접속 및 새로고침 동작 확인

------------------------------------------------------------------------

## 16. 운영 체크리스트

### 개발 PC에서 작업할 때

-   [ ] 프로젝트 경로가 `C:\Users\hunwo\Desktop\daejeon_project`인지
    확인
-   [ ] `.env`가 Git에 포함되지 않는지 확인
-   [ ] `npm run dev`로 로컬 실행 확인
-   [ ] `npm run build` 성공 확인
-   [ ] GitHub Desktop에서 변경 파일 확인
-   [ ] Commit
-   [ ] Push origin
-   [ ] Vercel 배포 완료 확인

### 노트북에서 작업할 때

-   [ ] GitHub Desktop 설치
-   [ ] GitHub 로그인
-   [ ] `heonoox/daejeon_project` Clone
-   [ ] 작업 전 Pull origin
-   [ ] `.env`는 별도로 안전하게 준비
-   [ ] 수정 후 Commit
-   [ ] Push origin
-   [ ] Vercel 자동 배포 확인

### API 데이터 갱신 시

-   [ ] 인증키 유효성 확인
-   [ ] 로컬 `.env` 사용
-   [ ] 신호등 수집 스크립트 실행
-   [ ] 교통정보 수집 스크립트 실행
-   [ ] 수집 건수 및 누락 확인
-   [ ] JSON/GeoJSON 결과 검증
-   [ ] 공개해도 되는 데이터만 GitHub에 커밋
-   [ ] Push 후 배포 확인

------------------------------------------------------------------------

## 17. 최종 정리

현재 프로젝트는 다음 상태다.

-   대전 OSM 기반 지도 데이터 약 20만 객체 확보
-   대전 공식 신호등 20,132개 좌표 확보
-   대전 도로소통정보 14,452개 링크 수집
-   지도 레이어를 개별적으로 제어하는 React-Leaflet 구현 버전 보유
-   트램 민트색 표시 및 차량 이동 시각화 구현 버전 보유
-   GitHub `heonoox/daejeon_project` 저장소 생성 및 연결
-   Vercel `daejeon-project` 프로젝트 Production 배포 성공
-   웹 주소: https://daejeon-project.vercel.app
-   PC가 꺼져 있어도 배포 사이트는 접속 가능
-   GitHub에 Push하면 Vercel이 자동으로 다시 배포
-   현재 교통정보 링크와 OSM 도로의 정확한 공간 매칭은 미완성
-   현재 차량 이동은 시각화이며 SUMO 수준의 실제 교통 시뮬레이션은 아님

**중요:** 이 문서는 대화에서 확인된 최종 상태와 수치, 파일 역할을 정리한
프로젝트 기록이다. 이전 대화에서 작성했던 모든 소스 파일의 전체 본문이
현재 기록에 남아 있지는 않으므로, 존재가 확인되지 않은 코드를 임의로
재작성해 "최종 코드"라고 싣지 않았다. 실제 최종 소스 코드는 GitHub
저장소와 로컬 프로젝트 파일을 기준으로 관리한다.

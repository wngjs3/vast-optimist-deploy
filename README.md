# Optimist on Vast

이 구성은 Vast에서 검증한 Optimist 커밋, CUDA 13.2.1 기반 이미지,
Python 3.12, uv 0.13.17, Inkling vLLM 패키지 버전을 고정합니다.
전체 구성의 검증 기준은 Linux x86-64, RTX PRO 6000 96 GB 한 장,
CUDA 13.2 호환 NVIDIA 드라이버입니다.

## 이미지 빌드와 템플릿 등록

Docker가 있는 Linux amd64 머신에서 이 디렉터리를 빌드합니다.
두 Python 환경 및 CUDA 패키지의 설치 공간과 빌드 캐시 공간이 필요합니다.
`REGISTRY_IMAGE`에는 사용 권한이 있는 비공개 레지스트리 경로와 태그를 지정합니다.

```bash
docker build --platform linux/amd64 -t "$REGISTRY_IMAGE" .
docker push "$REGISTRY_IMAGE"
```

Vast에서 새 템플릿의 **Image Path:Tag**에 이미지 경로를 넣고 SSH 모드를 선택합니다.
복원해 둔 볼륨을 사용할 때 Docker 옵션에 `-v V.<volume_id>:/models`를 지정합니다.
On-start에는 아래 한 줄을 넣습니다.

```bash
bash /opt/optimist-deploy/register-vast.sh
```

아직 모델을 복원하지 않았다면, 새 인스턴스에서 복원을 마친 뒤 이 명령을 한 번
실행합니다. 스크립트가 모델 캐시를 확인한 뒤 Supervisor에 두 서비스를 등록합니다.
SSH로 연결하면 두 서비스는 인스턴스의 루프백 포트 8000 및 8856에서 응답합니다.

## 모델 캐시 백업과 복원

이 백업에는 Optimist, LTX, Inkling 가중치와 이미 변환한 LTX 파일이 들어갑니다.
Vast 원본에서 126,946,637,490바이트(약 118 GiB)를 확인했습니다.
새 위치에서도 캐시 링크가 이어지도록 절대 경로를 상대 경로로 바꿉니다.
개인 키, 환경 변수, Hugging Face 토큰 및 이미지 빌드 캐시는 포함하지 않습니다.

현재 인스턴스의 백업 계획을 다시 확인할 수 있습니다.

```bash
ssh -T vast-optimist 'python3.12 - plan' < cache_bundle.py
```

아래는 AWS CLI가 인증되어 있고, 본인에게 쓰기 권한이 있는 **비공개** S3 경로를
`OPTIMIST_BACKUP_URI`에 지정한 경우입니다. Mac에 전체 아카이브를 만들지 않고
서버에서 스트리밍합니다. 다른 인스턴스의 볼륨으로 직접 복사하는 방식도 가능합니다.

```bash
set -o pipefail
ssh -T vast-optimist 'python3.12 - archive' < cache_bundle.py \
  | aws s3 cp - "$OPTIMIST_BACKUP_URI" --expected-size 127000000000 --only-show-errors
```

새 인스턴스에서 약 120 GiB 이상이 비어 있는 **빈** `/models`에 풉니다.
예를 들어 AWS CLI에 읽기 권한이 있을 경우 다음처럼 복원합니다.

```bash
set -o pipefail
mkdir -p /models
aws s3 cp "$OPTIMIST_BACKUP_URI" - --only-show-errors \
  | tar --no-same-owner -xf - -C /models
bash /opt/optimist-deploy/register-vast.sh
```

복원한 모델로 실행할 때는 Hugging Face 로그인이 필요 없습니다.
백업이 없다면, 두 모델의 Hugging Face 접근 권한이 있는 계정으로 새 인스턴스에서
아래 명령을 한 번 실행해 같은 캐시를 만들 수 있습니다. 다운로드 및 변환에는
시간이 걸립니다. 토큰은 Vast 템플릿에 넣을 필요가 없습니다.

```bash
HF_HOME=/models/hf /opt/Optimist/.venv/bin/hf auth login
bash /opt/optimist-deploy/prepare-models.sh
bash /opt/optimist-deploy/register-vast.sh
```

두 서비스가 준비되면 새 인스턴스에서 확인합니다.

```bash
curl -fsS http://127.0.0.1:8000/healthz
curl -fsS http://127.0.0.1:8856/v1/models
cd /opt/Optimist
JAX_PLATFORMS=cpu .venv/bin/python -m scripts.probe_policy_server --repeats 1
```

원본 인스턴스를 지우기 전에 새 인스턴스의 복원 및 추론까지 확인합니다.

"""ASGI application の生成"""

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path

import asyncio
from typing import TYPE_CHECKING

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from voicevox_engine import IRIS_ENGINE_VERSION
from voicevox_engine.aivm_manager import AivmManager
from voicevox_engine.app.dependencies import generate_mutability_allowed_verifier
from voicevox_engine.app.global_exceptions import configure_global_exception_handlers
from voicevox_engine.app.middlewares import configure_middlewares
from voicevox_engine.app.openapi_schema import (
    configure_openapi_schema,
    simplify_operation_ids,
)
from voicevox_engine.app.routers.aivm_models import generate_aivm_models_router
from voicevox_engine.app.routers.character import generate_character_router
from voicevox_engine.app.routers.engine_info import generate_engine_info_router
from voicevox_engine.app.routers.library import generate_library_router
from voicevox_engine.app.routers.morphing import generate_morphing_router
from voicevox_engine.app.routers.portal_page import generate_portal_page_router
from voicevox_engine.app.routers.preset import generate_preset_router
from voicevox_engine.app.routers.setting import generate_setting_router
from voicevox_engine.app.routers.tts_pipeline import generate_tts_pipeline_router
from voicevox_engine.app.routers.user_dict import generate_user_dict_router
from voicevox_engine.cancellable_engine import CancellableEngine
from voicevox_engine.core.core_adapter import CoreCharacter
from voicevox_engine.core.core_initializer import CoreManager
from voicevox_engine.engine_manifest import EngineManifest
from voicevox_engine.library.library_manager import LibraryManager
from voicevox_engine.preset.preset_manager import PresetManager
from voicevox_engine.resource_manager import ResourceManager
from voicevox_engine.setting.model import CorsPolicyMode
from voicevox_engine.setting.setting_manager import SettingHandler
from voicevox_engine.tts_pipeline.song_engine import SongEngineManager
from voicevox_engine.tts_pipeline.tts_engine import TTSEngineManager
from voicevox_engine.user_dict.user_dict_manager import UserDictionary
from voicevox_engine.utility.path_utility import engine_root
from voicevox_engine.utility.runtime_utility import is_development


if TYPE_CHECKING:
    from voicevox_engine.tts_pipeline.style_bert_vits2_tts_engine import (
        StyleBertVITS2TTSEngine,
    )

def generate_app(
    tts_engines: TTSEngineManager,
    song_engines: SongEngineManager,
    aivm_manager: AivmManager,
    core_manager: CoreManager,
    setting_loader: SettingHandler,
    preset_manager: PresetManager,
    user_dict: UserDictionary,
    engine_manifest: EngineManifest,
    library_manager: LibraryManager,
    cancellable_engine: CancellableEngine | None = None,
    character_info_dir: Path | None = None,
    cors_policy_mode: CorsPolicyMode = CorsPolicyMode.localapps,
    allow_origin: list[str] | None = None,
    disable_mutable_api: bool = False,
    on_shutdown: Callable[[], None] | None = None,
    iris_engine: "StyleBertVITS2TTSEngine | None" = None,
) -> FastAPI:
    """ASGI 'application' 仕様に準拠した AivisSpeech Engine アプリケーションインスタンスを生成する。"""
    if character_info_dir is None:
        character_info_dir = engine_root() / "resources" / "character_info"

    verify_mutability_allowed = generate_mutability_allowed_verifier(
        disable_mutable_api
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        """アプリケーションのシャットダウン時に終了処理コールバックを実行する。"""
        yield
        if on_shutdown is not None:
            on_shutdown()

    app = FastAPI(
        title=engine_manifest.name,
        description=f"{engine_manifest.brand_name} の音声合成エンジンです。",
        version=IRIS_ENGINE_VERSION,
        separate_input_output_schemas=False,  # Pydantic V1 のときのスキーマに合わせるため
        lifespan=lifespan if on_shutdown is not None else None,
    )

        # IRIS sleep / wake API
    if iris_engine is not None:

        class IrisRequestGate:
            def __init__(self, app):
                self.app = app
                self.lock = asyncio.Lock()

            async def __call__(self, scope, receive, send):
                if scope["type"] != "http":
                    await self.app(scope, receive, send)
                    return

                async with self.lock:
                    path = scope["path"]
                    allowed_paths = {
                        "/iris/status",
                        "/iris/sleep",
                        "/iris/wake",
                        "/version",
                        "/docs",
                        "/openapi.json",
                    }

                    state = iris_engine.iris_status()["state"]

                    if state != "ready" and path not in allowed_paths:
                        response = JSONResponse(
                            status_code=503,
                            content={
                                "detail": "IRIS Engine is not ready",
                                "state": state,
                            },
                        )
                        await response(scope, receive, send)
                        return

                    await self.app(scope, receive, send)

        app.add_middleware(IrisRequestGate)

        def verify_iris_local(request: Request):
            if request.client is None or request.client.host not in (
                "127.0.0.1",
                "::1",
            ):
                raise HTTPException(
                    status_code=403,
                    detail="IRIS API is local only",
                )

        @app.post(
            "/iris/sleep",
            dependencies=[Depends(verify_mutability_allowed)],
        )
        def iris_sleep(request: Request):
            verify_iris_local(request)
            iris_engine.iris_sleep()
            return iris_engine.iris_status()

        @app.post(
            "/iris/wake",
            dependencies=[Depends(verify_mutability_allowed)],
        )
        def iris_wake(request: Request):
            verify_iris_local(request)
            iris_engine.iris_wake()
            return iris_engine.iris_status()

        @app.get("/iris/status")
        def iris_status(request: Request):
            verify_iris_local(request)
            return iris_engine.iris_status()

    app = configure_middlewares(app, cors_policy_mode, allow_origin)
    app = configure_global_exception_handlers(app)

    resource_manager = ResourceManager(is_development())
    # resource_manager.register_dir(character_info_dir)

    core_version_list = core_manager.versions()

    def _get_core_characters(version: str | None) -> list[CoreCharacter]:
        version = version or core_manager.latest_version()
        core = core_manager.get_core(version)
        return core.characters

    # metas_store = MetasStore(
    #     character_info_dir,
    #     _get_core_characters,
    #     resource_manager,
    # )

    app.include_router(
        generate_tts_pipeline_router(
            tts_engines, song_engines, preset_manager, cancellable_engine
        )
    )
    app.include_router(generate_morphing_router(tts_engines, aivm_manager))
    app.include_router(generate_character_router(resource_manager, aivm_manager))
    if engine_manifest.supported_features.manage_library:
        app.include_router(
            generate_library_router(library_manager, verify_mutability_allowed)
        )
    # generate_aivm_models_router() は AivisSpeech Engine 独自追加ルーター
    app.include_router(generate_aivm_models_router(aivm_manager, tts_engines, verify_mutability_allowed))  # noqa # fmt: skip
    app.include_router(
        generate_preset_router(preset_manager, verify_mutability_allowed)
    )
    app.include_router(generate_user_dict_router(user_dict, verify_mutability_allowed))
    app.include_router(
        generate_setting_router(
            setting_loader,
            engine_manifest.brand_name,
            cors_policy_mode,
            allow_origin,
            verify_mutability_allowed,
        )
    )
    app.include_router(generate_engine_info_router(core_version_list, engine_manifest))
    app.include_router(generate_portal_page_router(engine_manifest.name))

    # NOTE: upstream は generate_unique_id_function で operation ID を簡略化しているが、
    # その方法では Body_* などの schema 名も変わり AivisSpeech エディタ側の生成コードと食い違うため、従来の方法を維持する
    app = simplify_operation_ids(app)
    app = configure_openapi_schema(
        app, engine_manifest.supported_features.manage_library
    )

    return app

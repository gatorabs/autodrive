from src.application.runtime.state import control_keys as keys
from src.domain.constants import calibration_ranges as ranges
from src.domain.constants.detour_constants import DEVIATION_COUNTER_CONTROL


def _item(key, label, value_range, hint=""):
    return {"key": key, "label": label, "range": value_range, "hint": hint}


GROUPS = {
    "perspective": [
        ("Ajuste fino dos cantos", [
            _item(keys.WARP_TL_X, "Superior esquerdo, horizontal", ranges.WARP_X_RANGE),
            _item(keys.WARP_TL_Y, "Superior esquerdo, vertical", ranges.WARP_Y_RANGE),
            _item(keys.WARP_TR_X, "Superior direito, horizontal", ranges.WARP_X_RANGE),
            _item(keys.WARP_TR_Y, "Superior direito, vertical", ranges.WARP_Y_RANGE),
            _item(keys.WARP_BL_X, "Inferior esquerdo, horizontal", ranges.WARP_X_RANGE),
            _item(keys.WARP_BL_Y, "Inferior esquerdo, vertical", ranges.WARP_Y_RANGE),
            _item(keys.WARP_BR_X, "Inferior direito, horizontal", ranges.WARP_X_RANGE),
            _item(keys.WARP_BR_Y, "Inferior direito, vertical", ranges.WARP_Y_RANGE),
        ]),
    ],
    "lane": [
        ("Condução", [
            _item(keys.SPEED, "Velocidade", ranges.SPEED_RANGE, "Potência do motor ao seguir a faixa."),
            _item(keys.DISTANCE, "Distância até a linha", ranges.DISTANCE_RANGE),
            _item(keys.SIDE, "Linha seguida (1 direita, 2 esquerda)", ranges.SIDE_RANGE),
        ]),
        ("Detecção das linhas", [
            _item(keys.FIRST_CANNY, "Sensibilidade de borda, mínima", ranges.CANNY_RANGE),
            _item(keys.SECOND_CANNY, "Sensibilidade de borda, máxima", ranges.CANNY_RANGE),
            _item(keys.LINES, "Linhas de varredura", ranges.LINES_RANGE),
        ]),
        ("Resposta da direção (PID)", [
            _item(keys.PID_KP, "Proporcional", ranges.KP_RANGE, "Maior vira com mais força."),
            _item(keys.PID_KI, "Integral", ranges.KI_RANGE, "Corrige um desvio constante."),
            _item(keys.PID_KD, "Derivativo", ranges.KD_RANGE, "Amortece a oscilação."),
        ]),
    ],
    "objects": [
        ("Pessoas", [
            _item(keys.PERSON_THRESHOLD, "Tamanho mínimo da pessoa", ranges.PERSON_RANGE),
            _item(keys.PEOPLE_REGION, "Largura da zona de parada (%)", ranges.PEOPLE_REGION_RANGE),
        ]),
        ("Placas e semáforo (tamanho mínimo)", [
            _item(keys.SEMAFORO_THRESHOLD, "Semáforo", ranges.TRAFFIC_LIGHT_RANGE),
            _item(keys.SIGN_STOP, "Placa de pare", ranges.SIGN_RANGE),
            _item(keys.SIGN_DETOUR, "Placa de desvio", ranges.SIGN_RANGE),
            _item(keys.SIGN_SPEED_BUMP, "Placa de lombada", ranges.SIGN_RANGE),
        ]),
    ],
    "advanced": [
        ("Confiança da detecção (0 a 10)", [
            _item(keys.BASE_CONFIDENCE, "YOLO", ranges.CONFIDENCE_RANGE),
            _item(keys.CUSTOM_CONFIDENCE, "YOLO personalizado", ranges.CONFIDENCE_RANGE),
            _item(keys.SEMAFORO_CONFIDENCE, "Semáforo", ranges.CONFIDENCE_RANGE),
        ]),
        ("Rampa de parada", [
            _item(keys.STOP_DECELERATION_STEP, "Passo de desaceleração", ranges.STOP_DECELERATION_STEP_RANGE),
            _item(keys.STOP_RAMP_INTERVAL, "Intervalo da rampa (s)", ranges.STOP_RAMP_INTERVAL_RANGE),
            _item(keys.SEMAFORO_STOP_DECELERATION_STEP, "Passo no semáforo", ranges.STOP_DECELERATION_STEP_RANGE),
            _item(keys.SEMAFORO_STOP_RAMP_INTERVAL, "Intervalo no semáforo (s)", ranges.STOP_RAMP_INTERVAL_RANGE),
        ]),
        ("Geral", [
            _item(keys.TIMESTAMP, "Tempo parado na placa (s)", ranges.TIMESTAMP_RANGE),
            _item(DEVIATION_COUNTER_CONTROL, "Contador de desvio", ranges.DEVIATION_COUNTER_RANGE),
        ]),
    ],
}

OPTIONS = [
    (keys.SHOW_INFO, "Mostrar informações de condução no vídeo"),
    (keys.SHOW_LINES, "Mostrar as linhas detectadas"),
    (keys.SHOW_ROI, "Abrir a vista de cima em outra janela"),
    (keys.NEW_PID, "Usar o PID versão 2"),
    (keys.SEND_LOGS, "Registrar as mensagens seriais"),
]

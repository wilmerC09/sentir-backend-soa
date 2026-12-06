import os
import sys

# Permite importar los módulos de la raíz de servicio-emergencias en Vercel
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app  # noqa: E402, F401

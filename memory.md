Usar release/proof.py e release/test_upgrade.py em diretório descartável, conforme README. A edição instalada usa Upscale.exe. Apenas testFalse.exe é o instalador real. O perfil de origem e a pasta anterior ficam preservados.
Na 2.0.0, comparar a versão estável com o operador estritamente maior. Validar também os links montados por docs/site.js.
2.0.1 • Rodar release/test_upgrade.py com --normal em cenário descartável e validar o instalador real sem /S. O aviso genérico da 2.0.0 não comprova corrupção do perfil.

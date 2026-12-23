# Licenças de terceiros

O código do Comparsa tem licença MIT, no arquivo `LICENSE`. O Comparsa é um projeto de fã, sem ligação com a Kefir. ROB RUN é marca da Kefir.

## O que vai junto com o código

| O que | Onde | Autoria | Licença |
|---|---|---|---|
| Barlow Condensed e Barlow Semi Condensed | `painel/fontes/` | The Barlow Project Authors, 2017 (github.com/jpt/barlow) | SIL Open Font License 1.1, texto em [OFL.txt](painel/fontes/OFL.txt) |
| CMU Pronouncing Dictionary | `dados/cmudict.dict` | Carnegie Mellon University, 1993 a 2015 (github.com/cmusphinx/cmudict) | BSD de duas cláusulas, texto abaixo |
| Falas de teste | `painel/fala-de-teste-en.wav` e `painel/fala-de-teste-pt.wav` | Geradas com o modelo de voz Kokoro-82M, de hexgrad (huggingface.co/hexgrad/Kokoro-82M) | Apache 2.0 |

## O que mais vai no instalador

Os textos completos ficam na pasta do programa: o do Python em `python\LICENSE.txt` e os das bibliotecas na pasta de cada uma, em `python\Lib\site-packages`. Os que elas não trazem estão no fim deste arquivo. O da Apache 2.0 está em `huggingface_hub-*.dist-info\licenses\LICENSE`.

| O que | Licença |
|---|---|
| Python | PSF License 2.0 |
| Microsoft Visual C++ Runtime (`vcruntime140*.dll` e `msvcp140*.dll`) | Distributable Code da Microsoft, nas condições citadas em `python\LICENSE.txt` |
| faster-whisper, CTranslate2, onnxruntime | MIT |
| Intel OpenMP Runtime e Intel oneMKL (vêm com o CTranslate2) | Intel Simplified Software License, texto abaixo |
| oneDNN (vem com o CTranslate2) | Apache 2.0 |
| Silero VAD (vem com o faster-whisper) | MIT |
| anthropic, huggingface_hub, tokenizers, flatbuffers, opentelemetry-api, packaging | Apache 2.0 |
| annotated-types, anyio, docstring_parser, filelock, h11, jiter, pydantic, pydantic_core, PyYAML, sniffio, truststore, typing-inspection | MIT |
| cffi | MIT-0 |
| click, colorama, fsspec, httpcore2, httpx2, idna, protobuf, pycparser, SoundCard | BSD de três cláusulas |
| numpy | BSD de três cláusulas, com partes 0BSD, MIT, Zlib e CC0 |
| tqdm | MPL 2.0 e MIT |
| typing_extensions | PSF License 2.0 |

## O que é baixado na primeira vez

| O que | De onde | Licença |
|---|---|---|
| Modelo Whisper "small", da OpenAI, convertido pela Systran | huggingface.co/Systran/faster-whisper-small | MIT |

## Textos

### CMU Pronouncing Dictionary

Copyright (C) 1993-2015 Carnegie Mellon University. All rights reserved.

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer. The contents of this file are deemed to be source code.
2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

This work was supported in part by funding from the Defense Advanced Research Projects Agency, the Office of Naval Research and the National Science Foundation of the United States of America, and by member companies of the Carnegie Mellon Sphinx Speech Consortium. We acknowledge the contributions of many volunteers to the expansion and improvement of this dictionary.

THIS SOFTWARE IS PROVIDED BY CARNEGIE MELLON UNIVERSITY "AS IS" AND ANY EXPRESSED OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL CARNEGIE MELLON UNIVERSITY NOR ITS EMPLOYEES BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

### Intel OpenMP Runtime e Intel oneMKL

Copyright (C) 1997-2025, Intel Corporation. All rights reserved.

Intel Simplified Software License (Version October 2022)

Use and Redistribution. You may use and redistribute the software, which is provided in binary form only, (the "Software"), without modification, provided the following conditions are met:

* Redistributions must reproduce the above copyright notice and these terms of use in the Software and in the documentation and/or other materials provided with the distribution.
* Neither the name of Intel nor the names of its suppliers may be used to endorse or promote products derived from this Software without specific prior written permission.
* No reverse engineering, decompilation, or disassembly of the Software is permitted, nor any modification or alteration of the Software or its operation at any time, including during execution.

No other licenses. Except as provided in the preceding section, Intel grants no licenses or other rights by implication, estoppel or otherwise to, patent, copyright, trademark, trade name, service mark or other intellectual property licenses or rights of Intel.

Third party software. "Third Party Software" means the files (if any) listed in the "third-party-software.txt" or other similarly-named text file that may be included with the Software. Third Party Software, even if included with the distribution of the Software, may be governed by separate license terms, including without limitation, third party license terms, open source software notices and terms, and/or other Intel software license terms. These separate license terms solely govern Your use of the Third Party Software.

DISCLAIMER. THIS SOFTWARE IS PROVIDED "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, AND NON-INFRINGEMENT ARE DISCLAIMED. THIS SOFTWARE IS NOT INTENDED FOR USE IN SYSTEMS OR APPLICATIONS WHERE FAILURE OF THE SOFTWARE MAY CAUSE PERSONAL INJURY OR DEATH AND YOU AGREE THAT YOU ARE FULLY RESPONSIBLE FOR ANY CLAIMS, COSTS, DAMAGES, EXPENSES, AND ATTORNEYS' FEES ARISING OUT OF ANY SUCH USE, EVEN IF ANY CLAIM ALLEGES THAT INTEL WAS NEGLIGENT REGARDING THE DESIGN OR MANUFACTURE OF THE SOFTWARE.

LIMITATION OF LIABILITY. IN NO EVENT WILL INTEL BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

No support. Intel may make changes to the Software, at any time without notice, and is not obligated to support, update or provide training for the Software.

Termination. Your right to use the Software is terminated in the event of your breach of this license.

Feedback. Should you provide Intel with comments, modifications, corrections, enhancements or other input ("Feedback") related to the Software, Intel will be free to use, disclose, reproduce, license or otherwise distribute or exploit the Feedback in its sole discretion without any obligations or restrictions of any kind, including without limitation, intellectual property rights or licensing obligations.

Compliance with laws. You agree to comply with all relevant laws and regulations governing your use, transfer, import or export (or prohibition thereof) of the Software.

Governing law. All disputes will be governed by the laws of the United States of America and the State of Delaware without reference to conflict of law principles and subject to the exclusive jurisdiction of the state or federal courts sitting in the State of Delaware, and each party agrees that it submits to the personal jurisdiction and venue of those courts and waives any objections. THE UNITED NATIONS CONVENTION ON CONTRACTS FOR THE INTERNATIONAL SALE OF GOODS (1980) IS SPECIFICALLY EXCLUDED AND WILL NOT APPLY TO THE SOFTWARE.

### Licença MIT de CTranslate2, onnxruntime, Silero VAD e Whisper

Copyright (c) 2018- SYSTRAN.
Copyright (c) 2019- The OpenNMT Authors.
Copyright (c) Microsoft Corporation
Copyright (c) 2020-present Silero Team
Copyright (c) 2022 OpenAI

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

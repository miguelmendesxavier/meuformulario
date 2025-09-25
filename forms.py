from flask import Flask, request, render_template_string, jsonify
from collections import Counter
import matplotlib.pyplot as plt
import io
import base64
import threading

app = Flask(__name__)

results_store = {}
store_lock = threading.Lock()

@app.route('/typeform_webhook', methods=['POST'])
def typeform_webhook():
    data = request.json
    # Use o campo 'Email' como user_id
    user_id = data.get('Email')
    answers_mc = []
    open_questions = []
    for ans in data.get('answers', []):
        if ans['type'] == 'choice':
            answers_mc.append(ans['choice']['label'])
        elif ans['type'] == 'text':
            open_questions.append(ans['text'])
    if user_id:
        with store_lock:
            results_store[user_id] = {
                'answers_mc': answers_mc,
                'open_questions': open_questions
            }
        return jsonify({'status': 'ok'}), 200
    else:
        return jsonify({'error': 'user_id não encontrado'}), 400

@app.route('/resultados')
def resultados():
    user_id = request.args.get('user_id')
    if not user_id or user_id not in results_store:
        return 'Usuário não encontrado', 404
    data = results_store[user_id]
    freq = Counter(data['answers_mc'])
    labels = list(freq.keys())
    sizes = list(freq.values())

    # Gerar gráfico de pizza
    fig, ax = plt.subplots()
    ax.pie(sizes, labels=labels, autopct='%1.1f%%')
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)

    # Renderizar HTML simples
    html = f'''
    <h2>Resultados do Usuário: {user_id}</h2>
    <h3>Gráfico de Frequência das Respostas</h3>
    <img src="data:image/png;base64,{img_base64}"/>
    <h3>Respostas às 3 questões abertas:</h3>
    <ul>
        <li>{data['open_questions'][0] if len(data['open_questions']) > 0 else ''}</li>
        <li>{data['open_questions'][1] if len(data['open_questions']) > 1 else ''}</li>
        <li>{data['open_questions'][2] if len(data['open_questions']) > 2 else ''}</li>
    </ul>
    '''
    return render_template_string(html)

if __name__ == '__main__':
    app.run(debug=True)
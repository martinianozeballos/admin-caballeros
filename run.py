from app import app

if __name__ == '__main__':
    # Puerto 5000: el panel se usa junto a la aplicación pública.
    app.run(debug=True, port=5000)

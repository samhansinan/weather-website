from flask import Flask, render_template,request, url_for,redirect,session,flash
import requests ,os
from functools import wraps

from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

# helper to get a new db connection each request
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="flaskdb"
    )


mydb = mysql.connector.connect(
    host = "localhost",
    user = "root",
    password = "",
    database = "flaskdb"

)



app = Flask(__name__)
app.secret_key = os.urandom(24)

def login_secure(f):
    @wraps(f) 
    def decorded_function(*args, **kwargs):
        if 'email' not in session:
            flash('Please login first')
            return render_template('login.html')
        return f(*args, **kwargs)
    
    return decorded_function
        

@app.route("/register", methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        city = request.form.get('city')
        password = request.form.get('password')

        print(name)
        print(email)
        print(phone)
        print(password)

        cursor = mydb.cursor()
        sql = "INSERT INTO users (name,email,phone,city,password) VALUES (%s,%s,%s,%s,%s)"
        values = (name, email, phone,city, password)
        cursor.execute(sql, values)
        mydb.commit()
        

    return render_template('index.html')

    

@app.route("/", methods =['GET','POST'])

def login():

    if request.method == "POST":

        email = request.form.get('email')
        password  = request.form.get('password')

        print(email)
        print(password)

        cursor =  mydb.cursor(dictionary=True)
        sql = "SELECT * FROM users WHERE email = %s"
        value = (email,)
        cursor.execute(sql, value)
        user = cursor.fetchone()
        cursor.close()

       
        if user and user["password"] == password:
            session["email"] = user["email"]  
            session["city"] = user["city"]

            return redirect("/home")
        
        else:
            err = "invalid username and password"
            
            return render_template('login.html', error=err)
           
            

    return render_template('login.html')

@app.route('/home',methods =['GET','POST'])
@login_secure
def home():

    APIKEY = 'Api-key'
    wheatherdata = None
    city = session.get('city','colombo')
    icon_url = None
    err = None

    if request.method == 'POST':
       
        usercity = request.form.get('city')
        if usercity:
            city = usercity
            session["city"] = city
           
            
    
    url = f'https://api.openweathermap.org/data/2.5/weather?q={city}&appid={APIKEY}&units=metric'
    res = requests.get(url)
    

    if res.status_code == 200:
        wheatherdata = res.json()

        if 'main' in wheatherdata and 'temp' in wheatherdata['main']:
             wheatherdata['main']['temp'] = round(wheatherdata['main']['temp'], 1)
        # ✅ use the correct variable name
        if 'wind' in wheatherdata and 'speed' in wheatherdata['wind']:
            wheatherdata['wind']['speed_kmh'] = round(wheatherdata['wind']['speed'] * 3.6, 1)

        if 'main' in wheatherdata and 'humidity' in wheatherdata['main']:
            wheatherdata['humidity'] = wheatherdata['main']['humidity']

        if 'weather' in wheatherdata and len(wheatherdata['weather']) > 0:
            condition = wheatherdata['weather'][0]['main']  # e.g. "Clear"

            weather_backgrounds = {
                "Clear": "static/gifs/clear.gif",
                "Clouds": "static/gifs/cloud.gif",
                "Rain": "static/gifs/rain.mp4",
                "Snow": "static/gifs/snow.gif",
                "Thunderstorm": "static/gifs/thunderstorm.gif",
                "Drizzle": "static/gifs/drizzle.gif",
                "Mist": "static/gifs/mist.gif"
            }

            background_gif = weather_backgrounds.get(condition, "static/gifs/default.gif")
        else:
            background_gif = "static/gifs/rain.gif"
    else:
        err =  "Please check the city name or your API key",usercity 

    return render_template('home.html',wheather= wheatherdata,city=city, err=err, icon_url=icon_url,background_gif=background_gif)

@app.route('/profile',methods =['GET','POST'])
def profile():

    email = session.get('email')
    mydb = get_db_connection()

    if not email:
        return redirect(url_for('login'))
    
    cursor = mydb.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        city = request.form.get('city')
        password = request.form.get('password')

    
        sql_update = "UPDATE users SET name=%s, phone=%s, city=%s, password=%s WHERE email=%s"
        cursor.execute(sql_update, (name, phone, city, password, email))
        mydb.commit()
        cursor.close()
        mydb.close()
        
        return redirect(url_for('home'))


    cursor.execute("SELECT name, phone, city, password FROM users WHERE email=%s", (email,))
    user = cursor.fetchone()
    print(user)
    
    cursor.close()
    mydb.close()
    
    

    return render_template('profile.html',user=user)

@app.route('/logout')
def logout():
    session.pop('email',None)
    session.pop("city", None)
    print('logout system')
    return redirect(url_for('login'))


if __name__ == "__main__":
    app.run(debug=True)
#!/usr/bin/env python3
import cgi, os, sys, re, subprocess
from configparser import ConfigParser, Error
#import cgitb; cgitb.enable()

os.environ['PATH'] += os.pathsep + '/usr/local/bin'

try: # Windows needs stdio set for binary mode.
    import msvcrt
    msvcrt.setmode (0, os.O_BINARY) # stdin  = 0
    msvcrt.setmode (1, os.O_BINARY) # stdout = 1
except ImportError:
    pass

form = cgi.FieldStorage()

# A nested FieldStorage instance holds the file
fileitem = form['file']

pattern = re.compile(r'Stream.*Video.*([0-9]{4,})x([0-9]{3,})')

# load videochecker.ini with default values for video previews or video showcase 
# (depending on passed variable checker_config = "videopreviews" or "videoshowcase")
config = form.getvalue('checker_config')
checker_config = {}
def read_checker_config():
    configparser = ConfigParser()
    try:
        configparser.read('videochecker.ini')
        checker_config['confname'] = configparser.get(config, 'confname') 
        if configparser.has_option(config, 'codec'):
            checker_config['codec'] = configparser.get(config, 'codec') 
        if configparser.has_option(config, 'width'):
            checker_config['width'] = configparser.get(config, 'width')
        if configparser.has_option(config, 'height'):
            checker_config['height'] = configparser.get(config, 'height')
        checker_config['duration'] = int(configparser.get(config, 'duration'))
        checker_config['duration_tolerance'] = int(configparser.get(config, 'duration_tolerance'))   
        checker_config['contact'] = configparser.get(config, 'contact')
        checker_config['year'] = configparser.get(config, 'year')
        if configparser.has_option(config, 'extension'):
            checker_config['extension'] = configparser.get(config, 'extension')
        if configparser.has_option(config, 'size'):
            checker_config['size'] = int(configparser.get(config, 'size'))
            checker_config['size_text'] = configparser.get(config, 'size_text')
        if configparser.has_option(config, 'ratio'):
            checker_config['ratio'] = float(configparser.get(config, 'ratio'))
        else:
            checker_config['ratio'] = 9.0 / 16.0
    except Error as e:
        print("error during videochecker.ini parsing: " + str(e), file=sys.stderr)
        raise

## get video width
def get_width(pathtovideo):
    p = subprocess.Popen(['ffmpeg', '-i', pathtovideo],
                         stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    stdout, stderr = p.communicate()
    match = pattern.search(stderr.decode('utf-8'))
    if match:
        x, y = list(map(int, match.groups()[0:2]))
    else:
        x = y = 0
    return x


## get video height
def get_height(pathtovideo):
    p = subprocess.Popen(['ffmpeg', '-i', pathtovideo],
                         stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    stdout, stderr = p.communicate()
    match = pattern.search(stderr.decode('utf-8'))
    if match:
        x, y = list(map(int, match.groups()[0:2]))
    else:
        x = y = 0
    return y

## get video duration
def get_duration(filename):
  result = subprocess.Popen(["ffprobe", filename],
  stdout = subprocess.PIPE, stderr = subprocess.STDOUT)
  s = [x for x in result.stdout.readlines() if b"Duration" in x]
  return (s[0])[18:20]


## get video codec
def get_codec(filename):
  result = subprocess.Popen(["ffprobe", filename],
  stdout = subprocess.PIPE, stderr = subprocess.STDOUT)
  s = [x for x in result.stdout.readlines() if b"Video:" in x]
  return (s[0])[29:33]


## check dimensions
def check_dimensions(filename):
    width = get_width(filename)
    height = get_height(filename)
    width_ok = False
    height_ok = False
    width_config = checker_config['width']
    height_config = checker_config['height']
    try:
        if width_config.find('>') >= 0:
            width_config = width_config[width_config.index('>')+1:]
            if width_config.find('=') >= 0:
                width_config = width_config[width_config.index('=')+1:]
                width_ok = width >= int(width_config)
            else:
                width_ok = width > int(width_config)
        else:
            width_ok = abs(width - int(width_config)) < 10

        if height_config.find('>') >= 0:
            height_config = height_config[height_config.index('>')+1:]
            if height_config.find('=') >= 0:
                height_config = height_config[height_config.index('=')+1:]
                height_ok = height >= int(height_config)
            else:
                height_ok = height > int(height_config)
        else:
            height_ok = abs(height - int(height_config)) < 10

        # check ratio
        if width > 0:
            ratio = float(height) / float(width)
            if abs(ratio - checker_config['ratio']) > 0.1:
                height_ok = width_ok = False

    except Error as e:
        print("error in videochecker.ini width or height option parsing: " + str(e), file=sys.stderr)
        raise

    return width_ok and height_ok
              

## check codec
codec = ""
def check_codec(filename):
    if 'codec' not in checker_config:
        return True
    c = get_codec(filename)
    if not checker_config['codec'] in c.decode('utf-8'):
        return False
    return True


## check duration
def check_duration(filename):
    t = get_duration(filename)
    if int(t) - checker_config['duration'] > checker_config['duration_tolerance']:
        return False
    return True


## check extension
def check_extension(filename):
    if 'extension' not in checker_config:
        return True
    if not checker_config['extension'] in filename:
        return False
    return True


## check size, optional
def check_size(filename):
    if 'size' not in checker_config:
        return True
    size = os.path.getsize(filename);
    if size < checker_config['size']:
        return True
    return False

def is_not_video_file(filename):
    if filename.endswith(('.avi', '.divx', '.m4u', '.m4v', '.mjpg', '.mkv', '.mov', '.mp4', '.mp4v', '.mpeg', '.mpeg1', '.mpeg4', '.mpg', '.wmv')):
        return False
    else:
        return True




message_upload = "" 
mess_size = "" 
mess_extension = "" 
mess_duration = "" 
mess_resolution = "" 
mess_codec = "" 
end_message = "" 
res_extension = "" 
res_size = "" 
res_duration = "" 
res_resolution = "" 
res_codec = "" 
button = ""
codec = ""

 # set variables
notcheck = "<b><font color=#BBBBBB>  </font></b>"
ok = "<b><font color=\"green\"> OK  </font></b>"
skipped = "<b><font color=\"green\"> skipped  </font></b>"
if config == "videoshowcase":
    button_back = "<form action=\"https://videochecker.afihm.org/videoshowcase.html\"><input class=\"btn btn-primary\" type=\"submit\" value=\"Back to the Checker\"></form>"
else:
    button_back = "<form action=\"https://videochecker.afihm.org\"><input class=\"btn btn-primary\" type=\"submit\" value=\"Back to the Checker\"></form>"

button_PCS = "<form action=\"https://new.precisionconference.com/\"><input class=\"btn btn-primary\" type=\"submit\" value=\"Go to PCS\"></form>"
button = button_back
end_message = "<b><font color=#428BCA> Congratulations! Your video complies to our technical requirements.<br>You can now upload it on PCS. <ul></font></b>"

# load configuration file
read_checker_config()

# Test if the file was uploaded
if fileitem.filename:
   # strip leading path from file name to avoid directory traversal attacks
   fn = os.path.basename(fileitem.filename)
   open('./uploads/' + fn, 'wb').write(fileitem.file.read())
   size = os.path.getsize('./uploads/' + fn);
   message_upload = 'The file "' + fn + '" was uploaded successfully (size=' + str(size) + ')'
   #message_upload = 'The file "' + fn + '" was uploaded successfully'
  
   if is_not_video_file('./uploads/' + fn):
       # mess_size = "<font color=#BBBBBB> video file size must not exceed <b>" + checker_config['size_text'] + "</b>  ............ NOT CHECKED </font>"
       # mess_extension = "<font color=#BBBBBB> video file must use the <b> MPEG-4 format (.mp4)</b> ..... NOT CHECKED  </font> "
       # mess_duration = "<font color=#BBBBBB> video duration must not exceed <b> " + str(checker_config['duration']) + " seconds </b> ........ NOT CHECKED </font>" 
       # mess_resolution = "<font color=#BBBBBB> video resolution must be at <b> " + str(checker_config['height']) + "p (" + str(checker_config['width']) + "x" + str(checker_config['height']) + ") </b> ...... NOT CHECKED </font>"
       # mess_codec = "<font color=#BBBBBB> video must use the <b> " + checker_config['codec']  + "</b> codec  ................. NOT CHECKED </font>"

       end_message = "<b><font color=\"red\">  Video format not recognized. We were not able to analyze the file. <br> Please submit a video file that complies to the technical requirements and check again. </font></b><ul>"
        
       button = button_back


   else:
       button = button_PCS

       codec = get_codec('./uploads/' + fn)

       # Check Size
       if 'size' in checker_config and check_size('./uploads/' + fn):
           #video_size = os.path.getsize('./uploads/' + fn);
           #mess_size = "video file size must not exceed <b> " + checker_config['size_text'] + " (current = " + str(video_size) +")</b> ............... " + ok
           mess_size = "video file size must not exceed <b> " + checker_config['size_text'] + "</b> ............... " + ok
           res_size = ""
       elif 'size' not in checker_config:
           mess_size = "size " + skipped
           res_size = ""
       else:
           mess_size = "video file size must not exceed <b> " + checker_config['size_text'] + "</b> ............... " +  "<span style=\"background-color: #FFA898\"><b><font color=#7A0000>File is too big</font></b></span>"
           res_size = "<li><b><font color=\"red\"> Your video file is too big (" + checker_config['size_text'] + " max) and will be rejected. You must re-encode your video so that your video file does not exceed " + checker_config['size_text'] + ", and check the re-encoded version again. </font></b></li>"
           end_message = "<b><font color=\"red\"> We identified some problems with your video:</font></b> <ul>"
           button = button_back      

       # Check Extension
       if 'extension' in checker_config and check_extension(fn):
           mess_extension =   "video file must use the <b> MPEG-4 format (.mp4)</b> ........ " + ok
           res_extension = ""
       elif 'extension' not in checker_config:
           mess_extension =   "extension " + skipped
           res_extension = ""
       else:
           mess_extension =  "video file must use the <b> MPEG-4 format (.mp4)</b> ........ " +  "<span style=\"background-color: #FFA898\"><b><font color=#7A0000>Wrong extension</font></b></span>"
           res_extension = "<li><b><font color=\"red\">  Your video has the wrong extension (" + checker_config['extension'] + " required), and will be rejected. Please re-encode your video with the appropriate settings (MP4 with H.264), and check the re-encoded version again. </font></b></li>"
           end_message = "<b><font color=\"red\"> We identified some problems with your video:</font></b> <ul>"
           button = button_back

      
           
       # Check Duration
       if check_duration('./uploads/' + fn):
           mess_duration =  "video duration must not exceed <b> " + str(checker_config['duration']) + " seconds</b></font> ..........." + ok
           res_duration = ""
       else:
           mess_duration =  "video duration must not exceed <b> " + str(checker_config['duration']) + " seconds</b></font> ........... " + "<span style=\"background-color: #FFA898\"><b><font color=#7A0000>Your video is too long </font></b></span>"
           res_duration = "<li><b><font color=\"red\"> Your video is too long, and will be rejected. You must shorten it so that its duration does not exceed " + str(checker_config['duration']) + " seconds, and check the shortened version again.</font></b></li>"
           end_message = "<b><font color=\"red\"> We identified some problems with your video:</font></b> <ul>"
           button = button_back

        # Check Resolution
       if 'width' in checker_config and 'height' in checker_config and check_dimensions('./uploads/' + fn):
           mess_resolution = "video resolution must be <b>" + str(checker_config['height']) + "p (" + str(checker_config['width']) + "x" + str(checker_config['height']) + ")</b> ........." + ok
           res_resolution = ""
       elif 'width' not in checker_config and 'height' not in checker_config:
           mess_resolution = "resolution " + skipped
           res_resolution = ""
       else:
           mess_resolution =  "video resolution must be at <b>" + str(checker_config['height']) + "p (" + str(checker_config['width']) + "x" + str(checker_config['height']) + ")</b> ......... " + "<span style=\"background-color: #FFA898\"><b><font color=#7A0000>Wrong resolution </font></b> </span>"
           res_resolution =  "<li><b><font color=\"red\"> Your video has the wrong resolution (" + str(checker_config['width']) + "x" + str(checker_config['height']) + " required) and will be rejected. You must change the video resolution to " + str(checker_config['width']) + "x" + str(checker_config['height']) + ", and check the resized version again (9:16 aspect ratio required).</font></b></li>"
           end_message = "<b><font color=\"red\"> We identified some problems with your video:</font></b> <ul>"
           button = button_back

       # Check Codec
       if 'codec' in checker_config and check_codec('./uploads/' + fn):
           mess_codec = "video should use the <b> " + checker_config['codec'] + "</b> codec ...................." + ok
           res_codec = ""
       elif 'codec' not in checker_config:
           mess_codec =   "codec " + skipped
           res_codec = ""
       else:
           mess_codec = "video should use the <b>" + checker_config['codec'] + "</b> codec .................... " + "<span style=\"background-color: #FFA898\"><b><font color=#7A0000>Wrong codec </font></b></span>"
           res_codec = '<li><b><font color=\"orange\"> Your video seems to have the wrong codec (' + codec + ' found but "' + checker_config['codec'] + '" required). Please try to re-encode your video with the appropriate settings, and check the re-encoded version again. </font></b></li>'
           end_message = '<b><font color=\"red\"> We identified some problems with your video:</font></b> <ul>'
           button = button_back

       # remove the video file
       try:
           os.remove('./uploads/' + fn)
       except OSError as e:
           print("problem removing ", './uploads/' + fn, str(e), file=sys.stderr)
           
else:
    message_upload = 'No file was uploaded'

   







print("""\
Content-Type: text/html\n
<html>

<head> 

<!-- CHI style CSS -->
<link rel="stylesheet" href="css/bootstrap.min.css">
<link rel="stylesheet" href="css/bootstrap-theme.min.css">
<link rel="stylesheet" href="css/mystyle.css">
<link rel="stylesheet" href="css/responsive.css">

<link rel="stylesheet" type="text/css" href="css/mystyle.css">

</head>

<body>

<title> CHI %s video checker</title>


<div class="padder">
"""% (checker_config['year'],))

#If the file was uploaded
if fileitem.filename:
    print("""\
<h1> Video Checker </h1>

<p>%s. Below is the report of the analysis.

<br>
<br>
<br>

<h2> %s %s Technical requirements : Analysis report </h2>
<ul>
<li> %s </li>
<li> %s </li>
<li> %s </li>
<li> %s </li>
<li> %s </li>
</ul>
<br>
%s %s %s %s %s %s </ul>
<br>
<br>
%s
<br>
<br>
<br>
<br>
<br>

<i> If you have any question, please contact us at <a href="mailto:%s?Subject=Video Checker">%s</a> </i>

<hr>
<copyright> <a href="http://afihm.org/"> <img src="http://afihm.org/img/afihm.png" alt="AFIHM" height="30"> </a> </copyright>
<br>
<copyright> Proudly sponsored by <a href="http://afihm.org/"> AFIHM</a>, the Francophone Human-Computer Interaction Association </copyright>
<p align="right"><font color=#BBBBBB size=1><i>Website design and development: <a href="http://fannychevalier.net/">Fanny Chevalier</a>, <a href="https://loki.lille.inria.fr/~huot/">Stephane Huot</a> &amp; <a href="http://recherche.enac.fr/~letondal/">Catherine Letondal</a> 2015-2016. Maintained by <a href="https://cristal.univ-lille.fr/~casiez/">Gery Casiez</a></i></font></p>
</div>

</body></html>
""" % (message_upload, checker_config['confname'], checker_config['year'], mess_size, mess_extension, mess_duration, mess_resolution, mess_codec, end_message, res_size, res_extension, res_duration, res_resolution, res_codec, button, checker_config['contact'], checker_config['contact'], ))






else:
    print("""\
There has been an error while uploading your file. Please try again.
<br>
<form action=\"%s\"><input class=\"btn btn-primary\" type=\"submit\" value=\"Back to the Checker\"></form>
<br>
<br>
<br>

<i> If you have any question, please contact us at <a href="mailto:%s?Subject=CHI Video Checker">%s</a> </i>

<hr>
<copyright> <a href="http://afihm.org/"> <img src="http://afihm.org/img/afihm.png" alt="AFIHM" height="30"> </a> </copyright>
<br>
<copyright> Proudly sponsored by <a href="http://afihm.org/"> AFIHM </a>, the Francophone Human-Computer Interaction Association </copyright>
<p align="right"><font color=#BBBBBB size=1><i>Website design and development: Fanny Chevalier & Stephane Huot, 2015</i></font></p>

</div>

</body></html>
""" % ("http://videochecker.afihm.org", checker_config['contact'], checker_config['contact'],))

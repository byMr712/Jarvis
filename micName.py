import speech_recognition as sr

for index, name in enumerate(sr.Microphone.list_microphone_names()):
  print('')
  print('Имя микрофона: "' + str(name) + '", его индекс "' + str(index) + '"')
  print('Это нужно скопировать: ' + str(name))
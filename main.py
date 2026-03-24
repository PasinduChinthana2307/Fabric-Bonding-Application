import os
import sys
import cv2
import threading
import numpy as np
from PyQt6.uic import loadUi
from PyQt6 import QtWidgets
from PyQt6.QtWidgets import QMainWindow
from PyQt6.QtWidgets import QWidget
from PyQt6.QtWidgets import QDialog, QApplication
from data_manager import add_part , get_part ,delete_part
from PyQt6.QtWidgets import QMessageBox
from custom_save import run_cv_process
from template_manager import save_template
from PyQt6.QtGui import QPixmap , QImage
from Automatic_design import auto_generate_points
from custom_load import run_matching
from Modbus_sender import send_points_to_plc
from capture_image import capture_image_live


def send_wrapper(points):
    success = send_points_to_plc(points)
    if success:
        print("Sent successfully")
    else:
        print("Failed to send")

class MainWindow(QMainWindow):
    def __init__(self):
        super(MainWindow,self).__init__()
        loadUi("windows\Main_window.ui",self)
        self.pushButton.clicked.connect(self.gotoOptionW)

    def gotoOptionW(self):
        widget.setCurrentIndex(1)

class OptionWindow(QMainWindow):
    def __init__(self):
        super(OptionWindow,self).__init__()
        loadUi("windows\Option_window.ui",self)
        self.pushButton.clicked.connect(self.gotoSearchW)
        self.pushButton_2.clicked.connect(self.gotoAutomaticW)

    def gotoSearchW(self):
        widget.setCurrentIndex(2)

    def gotoAutomaticW(self):
        self.auto_window = AutomaticWindow()
        self.auto_window.show()
           
class SearchWindow(QMainWindow):
    def __init__(self):
        super(SearchWindow,self).__init__()
        loadUi("windows\Search_window.ui",self)
        self.current_part = None
        self.pushButton_2.clicked.connect(self.gotoAddNewW)
        self.pushButton_3.clicked.connect(self.gotoOptionW)
        self.pushButton_4.clicked.connect(self.searchPart)
        self.pushButton_5.clicked.connect(self.deletePart)
        self.pushButton.clicked.connect(self.openLoadWindow)
        


    def openLoadWindow(self):
        if self.current_part is None:
            self.textBrowser.setText("Please search valid part first")
            return

        part_number, data = self.current_part

        self.load_window = LoadW(part_number,data["bed_color"],data["points"])
        self.load_window.show()    


    def gotoAddNewW(self):
        self.add_new_window = AddNewWindow()
        self.add_new_window.show()  

    def gotoOptionW(self):
        self.resetUI()
        widget.setCurrentIndex(1)

    def searchPart(self):
        part_number = self.lineEdit.text()
        result = get_part(part_number)

        if result:
            self.current_part = (part_number, result)
            msg = f"""Part Found !!!
        No of Points : {result["points"]}
        Bed colour : {result["bed_color"]}"""

            self.textBrowser.setText(msg)
            self.label.setText("If you want to continue with this part , Please press ""Load""")
            
        else:
            self.current_part = None
            self.textBrowser.setText("Part not found !!!")      

    def resetUI(self):
        # Clear input
        self.lineEdit.clear()

        # Clear text browser
        self.textBrowser.clear()

        # Reset labels
        self.label.setText("")

        # Reset stored data
        self.current_part = None


    def deletePart(self):
        part_number = self.lineEdit.text()

        success = delete_part(part_number)

        if success:
            print("Deleted:", part_number)
            self.label.setText("Deleted successfully")
        else:
            print("Part not found")
            self.label.setText("Part not found")

class AutomaticWindow(QWidget):
    def __init__(self):
        super(AutomaticWindow,self).__init__()
        loadUi("windows\Automatic1_Window.ui",self)
        self.pushButton.clicked.connect(self.gotoAutoDesignW)
        self.pushButton_2.clicked.connect(self.gotoCancelW)
        
        

    def gotoAutoDesignW(self):
        margin = self.spinBox_2.value()
        num_points = self.spinBox.value()
        bed_color = self.comboBox.currentText()

        if num_points > 0:
            image_path = "image11.png" 
            self.auto_design_window = AutDesignW(image_path, margin, num_points,bed_color)
            self.auto_design_window.show()
        else:
            print("Points must be greater than 0")



    def gotoCancelW(self):
        self.close()  
        
class AddNewWindow(QWidget):
    def __init__(self):
        super(AddNewWindow,self).__init__()
        loadUi("windows\Add_new_Window.ui",self)
        self.pushButton.clicked.connect(self.savePart)
        self.pushButton_2.clicked.connect(self.gotoCancelW)
        

    def savePart(self):
        part_number = self.lineEdit.text()
        points = self.spinBox.value()
        bed_color = self.comboBox.currentText()
        self.close()

        # Save metadata
        add_part(part_number, points, bed_color)

        # Run CV process
        cloth_contour, points_list, shape_mask, image = run_cv_process(points)

        if cloth_contour is None:
            print("CV failed")
            return

        # Save everything
        save_template(part_number, cloth_contour, points_list, shape_mask, image)

        print("Full data saved:", part_number)  

    def gotoCancelW(self):
        self.close()     

class AutomaticPreviewW(QWidget):
    def __init__(self):
        super(AutomaticPreviewW,self).__init__()
        loadUi("windows\AutomaticPreview_window.ui",self)

class AutDesignW(QWidget):
    def __init__(self,image_path,margin,num_points,bed_color):
        super(AutDesignW,self).__init__()
        loadUi("windows\AutoDesign_window.ui",self)

        self.image_path = image_path
        self.margin = margin
        self.num_points = num_points
        self.bed_color = bed_color

        points_list, output, shape_mask = auto_generate_points(image_path, margin, num_points+1) 

        rgb = cv2.cvtColor(output, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape

        qt_img = QImage(rgb.data, w, h, ch*w, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_img)

        # Display
        self.label.setPixmap(pixmap)
        self.label.setScaledContents(True)

        self.pushButton.clicked.connect(self.gotoStartW)
        self.pushButton_2.clicked.connect(self.gotoCancelW)

    def gotoCancelW(self):
        self.close()

    def gotoStartW(self):
        self.close()
        self.start_window = StartW(self.image_path, self.margin, self.num_points, self.bed_color)
        self.start_window.show()

class LoadW(QWidget):
    def __init__(self,part_number,bed_color,points):
        super(LoadW,self).__init__()
        loadUi("windows\Load_window.ui",self)

        self.part_number = part_number
        self.bed_color = bed_color
        self.points = points

        self.label_4.setText(part_number)  
        self.label_5.setText(str(points)) 
        self.label_6.setText(bed_color)  
        self.pushButton.clicked.connect(self.gotoLoad)    
        self.pushButton_3.clicked.connect(self.gotoReferenceW)
        self.pushButton_2.clicked.connect(self.gotoCancelW)

    def gotoLoad(self):
        base_path = os.path.join("data", self.part_number)

        ref_image_path = os.path.join(base_path, "image.jpg")
        points_path = os.path.join(base_path, "points.npy")

        # Example new image (you can later replace with camera input)
        new_image_path = "im_2_2.jpeg"

        self.customstart_window = CustomStartW(
            ref_image_path,
            points_path,
            new_image_path
        )
        self.customstart_window.show()

    def gotoCancelW(self):
        self.close()    

    def gotoReferenceW(self):
        self.reference_window = ReferenceW(self.part_number)
        self.reference_window.show()

class ReferenceW(QWidget):
    def __init__(self,part_number):
        super(ReferenceW,self).__init__()
        loadUi("windows\Reference_window.ui",self)
        
        self.part_number = part_number
        self.loadReference()
    
    def loadReference(self):
        base_path = os.path.join("data", self.part_number)

        image_path = os.path.join(base_path, "image.jpg")
        contour_path = os.path.join(base_path, "contour.npy")
        points_path = os.path.join(base_path, "points.npy")

        if not os.path.exists(image_path):
            self.label.setText("Image not found")
            return

        image = cv2.imread(image_path)
        contour = np.load(contour_path, allow_pickle=True)
        points = np.load(points_path, allow_pickle=True)

        image = cv2.resize(image, (600, 600))

        # Draw contour
        cv2.drawContours(image, [contour], -1, (0,255,0), 2)

        # Draw points
        for i, p in enumerate(points):
            x, y = int(p[0]), int(p[1])
            cv2.circle(image, (x,y), 5, (0,0,255), -1)
            cv2.putText(image, str(i+1), (x+5,y-5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,0,0), 1)

        # Convert to Qt
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape

        qt_img = QImage(rgb.data, w, h, ch*w, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_img)

        self.label.setPixmap(pixmap)
        self.label.setScaledContents(True)

class CustomStartW(QWidget):
    def __init__(self,ref_path,points_path,new_image_path):
        super(CustomStartW,self).__init__()
        loadUi("windows\CustomStart_window.ui",self)
        self.pushButton.clicked.connect(self.StartProcess)
        self.pushButton_2.clicked.connect(self.gotoCancelW)

        self.ref_path = ref_path
        self.points_path = points_path
        self.new_image_path = new_image_path
        
    def gotoCancelW(self):
        self.close()

    def StartProcess(self):
        points, output = run_matching(self.ref_path, self.points_path,self.new_image_path)

        #threading.Thread(target=send_points_to_plc, args=(points,)).start()

        threading.Thread(target=send_wrapper, args=(points,)).start()

        rgb = cv2.cvtColor(output, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape

        qt_img = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_img)

        # Display result
        self.label.setPixmap(pixmap)
        self.label.setScaledContents(True)

class StartW(QWidget):
    def __init__(self,image_path,margin,num_points,bed_color):
        super(StartW,self).__init__()
        loadUi("windows\Start_window.ui",self)

        self.image_path = image_path
        self.margin = margin
        self.num_points = num_points
        self.bed_color = bed_color

        self.pushButton.clicked.connect(self.StartProcess)
        self.pushButton_2.clicked.connect(self.gotoCancelW)

    def gotoCancelW(self):
        self.close()

    def StartProcess(self):

        points_list, output, shape_mask = auto_generate_points(self.image_path, self.margin, self.num_points+1) 
        
        #threading.Thread(target=send_points_to_plc, args=(points_list,)).start()

        send_points = points_list[:-1]

        threading.Thread(target=send_wrapper, args=(send_points,)).start()

app = QApplication(sys.argv)

widget = QtWidgets.QStackedWidget()
mainwindow = MainWindow()
optionwindow = OptionWindow()
searchwindow = SearchWindow()

widget.addWidget(mainwindow)
widget.addWidget(optionwindow)
widget.addWidget(searchwindow)

widget.setFixedWidth(800)
widget.setFixedHeight(600)
widget.show()

sys.exit(app.exec())
# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'mainWindowifQpEl.ui'
##
## Created by: Qt User Interface Compiler version 6.11.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (QApplication, QGroupBox, QMainWindow, QMenu,
    QMenuBar, QSizePolicy, QStatusBar, QVBoxLayout,
    QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(587, 411)
        self.action_Open_File = QAction(MainWindow)
        self.action_Open_File.setObjectName(u"action_Open_File")
        self.actionExport_as_PDF = QAction(MainWindow)
        self.actionExport_as_PDF.setObjectName(u"actionExport_as_PDF")
        self.actionExport_as_HTML = QAction(MainWindow)
        self.actionExport_as_HTML.setObjectName(u"actionExport_as_HTML")
        self.actionExport_as_Word_docx = QAction(MainWindow)
        self.actionExport_as_Word_docx.setObjectName(u"actionExport_as_Word_docx")
        self.actionExport_as_WSD = QAction(MainWindow)
        self.actionExport_as_WSD.setObjectName(u"actionExport_as_WSD")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.verticalLayout = QVBoxLayout(self.centralwidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.groupBox = QGroupBox(self.centralwidget)
        self.groupBox.setObjectName(u"groupBox")
        self.verticalLayout_2 = QVBoxLayout(self.groupBox)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.webEngineView_preview = QWebEngineView(self.groupBox)
        self.webEngineView_preview.setObjectName(u"webEngineView_preview")
        self.webEngineView_preview.setUrl(QUrl(u"about:blank"))

        self.verticalLayout_2.addWidget(self.webEngineView_preview)


        self.verticalLayout.addWidget(self.groupBox)

        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 587, 33))
        self.menu_File = QMenu(self.menubar)
        self.menu_File.setObjectName(u"menu_File")
        self.menuExport = QMenu(self.menubar)
        self.menuExport.setObjectName(u"menuExport")
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.menubar.addAction(self.menu_File.menuAction())
        self.menubar.addAction(self.menuExport.menuAction())
        self.menu_File.addAction(self.action_Open_File)
        self.menuExport.addAction(self.actionExport_as_PDF)
        self.menuExport.addAction(self.actionExport_as_HTML)
        self.menuExport.addAction(self.actionExport_as_Word_docx)
        self.menuExport.addAction(self.actionExport_as_WSD)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"EduConverter", None))
        self.action_Open_File.setText(QCoreApplication.translate("MainWindow", u"&Open File", None))
        self.actionExport_as_PDF.setText(QCoreApplication.translate("MainWindow", u"Export as PDF", None))
        self.actionExport_as_HTML.setText(QCoreApplication.translate("MainWindow", u"Export as HTML", None))
        self.actionExport_as_Word_docx.setText(QCoreApplication.translate("MainWindow", u"Export as Word(docx)", None))
        self.actionExport_as_WSD.setText(QCoreApplication.translate("MainWindow", u"Export as WSD", None))
        self.groupBox.setTitle(QCoreApplication.translate("MainWindow", u"Preview", None))
        self.menu_File.setTitle(QCoreApplication.translate("MainWindow", u"&File", None))
        self.menuExport.setTitle(QCoreApplication.translate("MainWindow", u"Export", None))
    # retranslateUi


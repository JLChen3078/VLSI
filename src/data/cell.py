class Cell:


    def __init__(
        self,
        name,
        width,
        height,
        terminal=False
    ):


        self.name=name


        self.width=width
        self.height=height

        self.area=width*height


        # center coordinate
        self.x=0.0
        self.y=0.0


        self.terminal=terminal


        self.nets=[]


        # optimization states

        self.gradient_x=0.0
        self.gradient_y=0.0

        self.direction_x=0.0
        self.direction_y=0.0



    def set_position(self,x,y):

        self.x=x
        self.y=y
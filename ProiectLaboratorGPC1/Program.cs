// See https://aka.ms/new-console-template for more information
using System;
using System.Runtime.InteropServices.Marshalling;

public class Program {
    public static void Main(string[] args)
    {
        Console.WriteLine("Hello, World!");
        ushort shortVar = 12;
        char charVar = (char)12;
        charVar=(char)shortVar;
        Console.WriteLine("destinationVar: {0}\n", charVar);

        //tipuri in virgula mobila
        // tipul decimal este destinat calculelor monetare
        decimal valoareMonetara = /* 28 de pozitii zecimale */ 12;


        // cum se afiseaza o variabila la consola
        int age = 20;
        Console.WriteLine("Nume: " + age);
        Console.WriteLine("Nume: {}", age);
        Console.WriteLine($"Nume: {age}");

        // enumeratii
        Directions goFirst = Directions.west;
        var goNext = Directions.south;


        // tablourile -- Array
        Directions[] directiiDeEfectuat = new Directions[0];

        directiiDeEfectuat = new Directions[4] { Directions.east , Directions.south, Directions.south, Directions.east};

        int[,] arrayMatrice = new int[,] { { 1, 2 }, { 2, 1 }, { 0, 0 } };
        
        // BUcla for-each
        foreach ( int nume in arrayMatrice)
        {
            // Println
        }


    }

    class DemoSchimb
    {
        public static void Schimb(ref int i, ref int j)
        {
            int t;
            t = i;
            i = j;
            j = t;
        }

        public static void Main2 ()
        {
            int x = 10, y = 20;
            Console.WriteLine($"x={x}, y={y}");
            Schimb(ref x, ref y);
            Console.WriteLine($"x dupa schimb={x}, y={y}");

            bool estePatrat;
            Console
            .WriteLine($" aria={new Dreptunghi(2, 3).InfoDreptunghi_si_Arie(out estePatrat)}  estePatrat={estePatrat}");



        }
    }


    class Dreptunghi
    {
        int l, L;

        public Dreptunghi (int i, int j )
        {
            l = i;
            L = j;
        }
        public int InfoDreptunghi_si_Arie(out bool patrat)
        {
            if (l == L)
                patrat = true;
            else
                patrat = false;
            return l * L;
        }
    }

    enum Directions
    {
        north, east, south, west

    };

    enum ErrorCode :ushort
    {
        None=0,
        Unknown=0,
        ConnectionLOst=12,
        OutlierREading=200,
    }

}

